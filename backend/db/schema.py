import logging
from collections.abc import Callable
from functools import wraps
from typing import TypeVar

import pyodbc

from backend.db.connection import get_sync_connection

logger = logging.getLogger(__name__)

_F = TypeVar("_F", bound=Callable[..., None])
_ENSURED_SCHEMA: set[str] = set()


def _once(key: str) -> Callable[[_F], _F]:
    """Skip expensive remote DDL checks after the first successful run in-process."""

    def decorator(func: _F) -> _F:
        @wraps(func)
        def wrapper(*args: object, **kwargs: object) -> None:
            if key in _ENSURED_SCHEMA:
                return None
            func(*args, **kwargs)
            _ENSURED_SCHEMA.add(key)
            return None

        return wrapper  # type: ignore[return-value]

    return decorator


@_once("users")
def ensure_users_view_exists() -> None:
    """Create UsersView read model table if it does not already exist."""
    connection = get_sync_connection()
    try:
        cursor = connection.cursor()
        try:
            cursor.execute(
                """
                IF OBJECT_ID(N'dbo.UsersView', N'U') IS NULL
                BEGIN
                    CREATE TABLE UsersView (
                        UserId UNIQUEIDENTIFIER NOT NULL PRIMARY KEY,
                        Username VARCHAR(150) NOT NULL UNIQUE,
                        PasswordHash VARCHAR(255) NOT NULL,
                        Role VARCHAR(20) NOT NULL,
                        BranchId UNIQUEIDENTIFIER NULL
                    );
                END
                """
            )
            cursor.execute(
                """
                IF OBJECT_ID(N'dbo.UsersView', N'U') IS NOT NULL
                   AND COL_LENGTH(N'dbo.UsersView', N'BranchId') IS NULL
                BEGIN
                    ALTER TABLE UsersView ADD BranchId UNIQUEIDENTIFIER NULL;
                END
                """
            )
            connection.commit()
        finally:
            cursor.close()
    except pyodbc.Error:
        connection.rollback()
        logger.exception("Failed to ensure UsersView table exists")
        raise
    finally:
        connection.close()


@_once("loans")
def ensure_loans_view_exists() -> None:
    """Create LoansView read model table if it does not already exist."""
    connection = get_sync_connection()
    try:
        cursor = connection.cursor()
        try:
            cursor.execute(
                """
                IF OBJECT_ID(N'dbo.LoansView', N'U') IS NULL
                BEGIN
                    CREATE TABLE LoansView (
                        LoanId UNIQUEIDENTIFIER NOT NULL PRIMARY KEY,
                        BookId UNIQUEIDENTIFIER NOT NULL,
                        BookTitle NVARCHAR(255) NOT NULL,
                        UserId UNIQUEIDENTIFIER NOT NULL,
                        Username VARCHAR(150) NOT NULL,
                        BorrowedAt DATETIME NOT NULL DEFAULT GETDATE(),
                        DueDate DATETIME NULL,
                        ReturnedAt DATETIME NULL,
                        IsActive BIT NOT NULL DEFAULT 1,
                        BranchId UNIQUEIDENTIFIER NULL
                    );
                END
                """
            )
            cursor.execute(
                """
                IF OBJECT_ID(N'dbo.LoansView', N'U') IS NOT NULL
                   AND COL_LENGTH(N'dbo.LoansView', N'DueDate') IS NULL
                BEGIN
                    ALTER TABLE LoansView ADD DueDate DATETIME NULL;
                END
                """
            )
            cursor.execute(
                """
                IF OBJECT_ID(N'dbo.LoansView', N'U') IS NOT NULL
                   AND COL_LENGTH(N'dbo.LoansView', N'DueDate') IS NOT NULL
                BEGIN
                    UPDATE LoansView
                    SET DueDate = DATEADD(day, 60, BorrowedAt)
                    WHERE DueDate IS NULL;
                END
                """
            )
            cursor.execute(
                """
                IF OBJECT_ID(N'dbo.LoansView', N'U') IS NOT NULL
                   AND COL_LENGTH(N'dbo.LoansView', N'BranchId') IS NULL
                BEGIN
                    ALTER TABLE LoansView ADD BranchId UNIQUEIDENTIFIER NULL;
                END
                """
            )
            connection.commit()
        finally:
            cursor.close()
    except pyodbc.Error:
        connection.rollback()
        logger.exception("Failed to ensure LoansView table exists")
        raise
    finally:
        connection.close()


@_once("branches")
def ensure_branches_schema_exists() -> None:
    """Create BranchesView, BranchStockView, and WishlistView if needed."""
    connection = get_sync_connection()
    try:
        cursor = connection.cursor()
        try:
            cursor.execute(
                """
                IF OBJECT_ID(N'dbo.BranchesView', N'U') IS NULL
                BEGIN
                    CREATE TABLE BranchesView (
                        BranchId UNIQUEIDENTIFIER NOT NULL PRIMARY KEY,
                        Name NVARCHAR(100) NOT NULL UNIQUE,
                        Code VARCHAR(40) NOT NULL UNIQUE,
                        Address NVARCHAR(255) NULL,
                        IsActive BIT NOT NULL DEFAULT 1
                    );
                END

                IF OBJECT_ID(N'dbo.BranchStockView', N'U') IS NULL
                BEGIN
                    CREATE TABLE BranchStockView (
                        BranchId UNIQUEIDENTIFIER NOT NULL,
                        BookId UNIQUEIDENTIFIER NOT NULL,
                        TotalCopies INT NOT NULL,
                        AvailableCopies INT NOT NULL,
                        CONSTRAINT PK_BranchStockView PRIMARY KEY (BranchId, BookId)
                    );
                END

                IF OBJECT_ID(N'dbo.WishlistView', N'U') IS NULL
                BEGIN
                    CREATE TABLE WishlistView (
                        WishlistItemId UNIQUEIDENTIFIER NOT NULL PRIMARY KEY,
                        UserId UNIQUEIDENTIFIER NOT NULL,
                        BookId UNIQUEIDENTIFIER NOT NULL,
                        CreatedAt DATETIME NOT NULL DEFAULT GETDATE(),
                        CONSTRAINT UQ_WishlistUserBook UNIQUE (UserId, BookId)
                    );
                END
                """
            )
            connection.commit()
        finally:
            cursor.close()
    except pyodbc.Error:
        connection.rollback()
        logger.exception("Failed to ensure branches/wishlist schema exists")
        raise
    finally:
        connection.close()


@_once("books_cover")
def ensure_books_view_cover_column_exists() -> None:
    """Add optional cover image support to an existing BooksView table."""
    connection = get_sync_connection()
    try:
        cursor = connection.cursor()
        try:
            cursor.execute(
                """
                IF OBJECT_ID(N'dbo.BooksView', N'U') IS NOT NULL
                   AND COL_LENGTH(N'dbo.BooksView', N'CoverImageUrl') IS NULL
                BEGIN
                    ALTER TABLE BooksView ADD CoverImageUrl NVARCHAR(1000) NULL;
                END
                """
            )
            connection.commit()
        finally:
            cursor.close()
    except pyodbc.Error:
        connection.rollback()
        logger.exception("Failed to ensure BooksView CoverImageUrl column exists")
        raise
    finally:
        connection.close()
