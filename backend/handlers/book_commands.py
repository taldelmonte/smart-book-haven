import asyncio
import logging
from typing import Any
from uuid import UUID, uuid4

import pyodbc

from backend.db.connection import get_sync_connection
from backend.db.schema import (
    ensure_books_view_cover_column_exists,
    ensure_branches_schema_exists,
    ensure_loans_view_exists,
    ensure_users_view_exists,
)
from backend.event_store.repository import EventStoreRepository
from backend.projections.books import BooksProjection
from backend.projections.loans import LoansProjection
from backend.schemas.book import (
    BorrowBookRequest,
    CreateBookRequest,
    UpdateBookRequest,
)
from backend.schemas.event import AppendEventResult

_BLOCKED_USERNAMES = {"library", "admin", "system", "guest", "anonymous"}

logger = logging.getLogger(__name__)

AGGREGATE_TYPE_BOOK = "Book"
AGGREGATE_TYPE_LOAN = "Loan"
EVENT_TYPE_BOOK_CREATED = "BookCreated"
EVENT_TYPE_BOOK_BORROWED = "BookBorrowed"
EVENT_TYPE_BOOK_RETURNED = "BookReturned"
EVENT_TYPE_BOOK_UPDATED = "BookUpdated"
EVENT_TYPE_BOOK_DELETED = "BookDeleted"


class BookCommandHandler:
    """Handles write-side book commands via the event store."""

    def __init__(
        self,
        event_store: EventStoreRepository | None = None,
        books_projection: BooksProjection | None = None,
        loans_projection: LoansProjection | None = None,
    ) -> None:
        self._event_store = event_store or EventStoreRepository()
        self._books_projection = books_projection or BooksProjection()
        self._loans_projection = loans_projection or LoansProjection()

    async def create_book(self, command: CreateBookRequest) -> AppendEventResult:
        aggregate_id = uuid4()
        event_data: dict[str, Any] = {
            "title": command.title,
            "author": command.author,
            "genre": command.genre,
            "isbn": command.isbn,
            "publication_year": command.publication_year,
            "total_copies": command.total_copies,
            "available_copies": command.total_copies,
            "cover_image_url": command.cover_image_url,
        }
        return await asyncio.to_thread(
            _persist_book_created_sync,
            aggregate_id,
            command.title,
            command.author,
            command.genre,
            command.isbn,
            command.publication_year,
            command.total_copies,
            command.cover_image_url,
            event_data,
        )

    async def borrow_book(
        self,
        book_id: UUID,
        command: BorrowBookRequest,
        branch_id: UUID | None = None,
    ) -> tuple[AppendEventResult, UUID]:
        ensure_loans_view_exists()
        ensure_users_view_exists()
        ensure_branches_schema_exists()

        if branch_id is None:
            raise ValueError(
                "Librarian is not assigned to a branch. "
                "Re-run branch seeding or link the staff account to a branch."
            )
        if not _is_valid_registered_username(command.username):
            raise ValueError("User not found")

        return await asyncio.to_thread(
            _assign_book_sync,
            book_id,
            command.username.strip(),
            command.user_id,
            branch_id,
        )

    async def return_book(self, loan_id: UUID) -> AppendEventResult:
        ensure_loans_view_exists()
        return await asyncio.to_thread(_persist_book_returned_sync, loan_id)

    async def update_book(self, book_id: UUID, command: UpdateBookRequest) -> AppendEventResult:
        return await asyncio.to_thread(_persist_book_updated_sync, book_id, command)

    async def delete_book(self, book_id: UUID) -> AppendEventResult:
        ensure_loans_view_exists()
        return await asyncio.to_thread(_persist_book_deleted_sync, book_id)


def _is_valid_registered_username(username: str) -> bool:
    cleaned = username.strip().lower()
    if not cleaned or cleaned in _BLOCKED_USERNAMES:
        return False
    if "library" in cleaned:
        return False
    return True


def _assign_book_sync(
    book_id: UUID,
    username: str,
    requested_user_id: UUID | None,
    branch_id: UUID,
) -> tuple[AppendEventResult, UUID]:
    """Assign a book using indexed lookups and a single DB connection (no full catalog load)."""
    connection = get_sync_connection()
    try:
        cursor = connection.cursor()
        try:
            cursor.execute(
                """
                SELECT Title
                FROM BooksView
                WHERE BookId = ?;
                """,
                (str(book_id),),
            )
            book_row = cursor.fetchone()
            if book_row is None:
                raise ValueError("Book not found")
            book_title = str(book_row[0])

            # Username is UNIQUE in UsersView — seek via unique index.
            cursor.execute(
                """
                SELECT UserId, Username, Role
                FROM UsersView
                WHERE Username = ?;
                """,
                (username,),
            )
            user_row = cursor.fetchone()
            if user_row is None:
                raise ValueError("User not found")
            user_id = UUID(str(user_row[0]))
            resolved_username = str(user_row[1])
            role = str(user_row[2])
            if requested_user_id is not None and user_id != requested_user_id:
                raise ValueError("Borrower username does not match the registered account")
            if role != "Reader":
                raise ValueError("User is not a Reader")

            cursor.execute(
                """
                SELECT COUNT(*)
                FROM LoansView
                WHERE UserId = ? AND BookId = ? AND IsActive = 1;
                """,
                (str(user_id), str(book_id)),
            )
            active_row = cursor.fetchone()
            if active_row and int(active_row[0]) > 0:
                raise ValueError("User already has an active loan for this book")

            cursor.execute(
                """
                SELECT AvailableCopies
                FROM BranchStockView
                WHERE BranchId = ? AND BookId = ?;
                """,
                (str(branch_id), str(book_id)),
            )
            stock_row = cursor.fetchone()
            if stock_row is None or int(stock_row[0]) <= 0:
                raise ValueError("No available copies in this branch")
        finally:
            cursor.close()

        loan_id = uuid4()
        version = _get_next_version_sync(connection, book_id)
        event_data: dict[str, Any] = {
            "book_id": str(book_id),
            "loan_id": str(loan_id),
            "user_id": str(user_id),
            "username": resolved_username,
            "branch_id": str(branch_id),
            "copies": 1,
        }
        result = EventStoreRepository._append_event_sync(
            connection,
            book_id,
            AGGREGATE_TYPE_BOOK,
            EVENT_TYPE_BOOK_BORROWED,
            event_data,
            version=version,
        )
        cursor = connection.cursor()
        try:
            cursor.execute(
                """
                UPDATE BranchStockView
                SET AvailableCopies = AvailableCopies - 1
                WHERE BranchId = ? AND BookId = ? AND AvailableCopies > 0;
                """,
                (str(branch_id), str(book_id)),
            )
            if cursor.rowcount == 0:
                raise ValueError("No available copies in this branch")
            cursor.execute(
                """
                UPDATE BooksView
                SET AvailableCopies = CASE
                    WHEN AvailableCopies >= 1 THEN AvailableCopies - 1
                    ELSE 0
                END
                WHERE BookId = ?;
                """,
                (str(book_id),),
            )
        finally:
            cursor.close()

        LoansProjection._project_loan_created_sync(
            connection,
            loan_id,
            book_id,
            book_title,
            user_id,
            resolved_username,
            branch_id=branch_id,
        )
        connection.commit()
        return result, loan_id
    except pyodbc.Error:
        connection.rollback()
        raise
    except ValueError:
        connection.rollback()
        raise
    finally:
        connection.close()


def _get_next_version_sync(connection: pyodbc.Connection, aggregate_id: UUID) -> int:
    return EventStoreRepository._get_next_version_sync(connection, aggregate_id)


def _persist_book_created_sync(
    aggregate_id: UUID,
    title: str,
    author: str,
    genre: str,
    isbn: str,
    publication_year: int,
    total_copies: int,
    cover_image_url: str | None,
    event_data: dict[str, Any],
) -> AppendEventResult:
    del publication_year
    ensure_books_view_cover_column_exists()
    connection = get_sync_connection()
    try:
        result = EventStoreRepository._append_event_sync(
            connection,
            aggregate_id,
            AGGREGATE_TYPE_BOOK,
            EVENT_TYPE_BOOK_CREATED,
            event_data,
            version=1,
        )
        BooksProjection._project_book_created_sync(
            connection,
            aggregate_id,
            title,
            author,
            genre,
            isbn,
            total_copies,
            cover_image_url,
        )
        connection.commit()
        return result
    except pyodbc.Error:
        connection.rollback()
        raise
    finally:
        connection.close()


def _persist_book_returned_sync(loan_id: UUID) -> AppendEventResult:
    connection = get_sync_connection()
    try:
        cursor = connection.cursor()
        try:
            cursor.execute(
                """
                SELECT BookId, BranchId
                FROM LoansView
                WHERE LoanId = ? AND IsActive = 1;
                """,
                (str(loan_id),),
            )
            row = cursor.fetchone()
            if row is None:
                raise ValueError("Active loan not found")
            book_id = UUID(str(row[0]))
            branch_id = UUID(str(row[1])) if row[1] is not None else None
        finally:
            cursor.close()

        version = _get_next_version_sync(connection, book_id)
        event_data: dict[str, Any] = {
            "loan_id": str(loan_id),
            "book_id": str(book_id),
            "copies": 1,
        }
        if branch_id is not None:
            event_data["branch_id"] = str(branch_id)
        result = EventStoreRepository._append_event_sync(
            connection,
            book_id,
            AGGREGATE_TYPE_BOOK,
            EVENT_TYPE_BOOK_RETURNED,
            event_data,
            version=version,
        )
        LoansProjection._project_loan_returned_sync(connection, loan_id)
        if branch_id is not None:
            cursor = connection.cursor()
            try:
                cursor.execute(
                    """
                    UPDATE BranchStockView
                    SET AvailableCopies = CASE
                        WHEN AvailableCopies + 1 > TotalCopies THEN TotalCopies
                        ELSE AvailableCopies + 1
                    END
                    WHERE BranchId = ? AND BookId = ?;
                    """,
                    (str(branch_id), str(book_id)),
                )
                cursor.execute(
                    """
                    UPDATE BooksView
                    SET AvailableCopies = CASE
                        WHEN AvailableCopies + 1 > TotalCopies THEN TotalCopies
                        ELSE AvailableCopies + 1
                    END
                    WHERE BookId = ?;
                    """,
                    (str(book_id),),
                )
            finally:
                cursor.close()
        else:
            BooksProjection._project_book_returned_sync(connection, book_id, 1)
        connection.commit()
        return result
    except pyodbc.Error:
        connection.rollback()
        raise
    finally:
        connection.close()


def _persist_book_updated_sync(book_id: UUID, command: UpdateBookRequest) -> AppendEventResult:
    ensure_books_view_cover_column_exists()
    connection = get_sync_connection()
    try:
        cursor = connection.cursor()
        try:
            cursor.execute(
                """
                SELECT TotalCopies, AvailableCopies
                FROM BooksView
                WHERE BookId = ?;
                """,
                (str(book_id),),
            )
            row = cursor.fetchone()
            if row is None:
                raise ValueError("Book not found")
            old_total = int(row[0])
            old_available = int(row[1])
        finally:
            cursor.close()

        borrowed = old_total - old_available
        if command.total_copies < borrowed:
            raise ValueError("Total copies cannot be less than currently borrowed copies")
        new_available = command.total_copies - borrowed

        version = _get_next_version_sync(connection, book_id)
        event_data: dict[str, Any] = {
            "title": command.title,
            "author": command.author,
            "genre": command.genre,
            "isbn": command.isbn,
            "publication_year": command.publication_year,
            "total_copies": command.total_copies,
            "available_copies": new_available,
            "cover_image_url": command.cover_image_url,
        }
        result = EventStoreRepository._append_event_sync(
            connection,
            book_id,
            AGGREGATE_TYPE_BOOK,
            EVENT_TYPE_BOOK_UPDATED,
            event_data,
            version=version,
        )
        BooksProjection._project_book_updated_sync(
            connection,
            book_id,
            command.title,
            command.author,
            command.genre,
            command.isbn,
            command.total_copies,
            new_available,
            command.cover_image_url,
        )
        connection.commit()
        return result
    except pyodbc.Error:
        connection.rollback()
        raise
    finally:
        connection.close()


def _persist_book_deleted_sync(book_id: UUID) -> AppendEventResult:
    connection = get_sync_connection()
    try:
        cursor = connection.cursor()
        try:
            cursor.execute(
                "SELECT COUNT(*) FROM LoansView WHERE BookId = ? AND IsActive = 1;",
                (str(book_id),),
            )
            row = cursor.fetchone()
            if row and int(row[0]) > 0:
                raise ValueError("Cannot delete a book with active loans")
        finally:
            cursor.close()

        version = _get_next_version_sync(connection, book_id)
        event_data: dict[str, Any] = {"book_id": str(book_id)}
        result = EventStoreRepository._append_event_sync(
            connection,
            book_id,
            AGGREGATE_TYPE_BOOK,
            EVENT_TYPE_BOOK_DELETED,
            event_data,
            version=version,
        )
        BooksProjection._project_book_deleted_sync(connection, book_id)
        connection.commit()
        return result
    except pyodbc.Error:
        connection.rollback()
        raise
    finally:
        connection.close()
