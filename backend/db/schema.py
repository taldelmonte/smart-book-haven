import logging

import pyodbc

from backend.db.connection import get_sync_connection

logger = logging.getLogger(__name__)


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
                        Role VARCHAR(20) NOT NULL
                    );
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
                        ReturnedAt DATETIME NULL,
                        IsActive BIT NOT NULL DEFAULT 1
                    );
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
