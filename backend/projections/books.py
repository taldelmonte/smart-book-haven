import asyncio
import logging
from uuid import UUID

import pyodbc

from backend.db.connection import get_connection

logger = logging.getLogger(__name__)


class BooksProjection:
    """Projects book domain events into the BooksView read model."""

    async def project_book_created(
        self,
        book_id: UUID,
        title: str,
        author: str,
        genre: str,
        isbn: str,
        total_copies: int,
        cover_image_url: str | None = None,
    ) -> None:
        connection = await get_connection()
        try:
            await asyncio.to_thread(
                self._project_book_created_sync,
                connection,
                book_id,
                title,
                author,
                genre,
                isbn,
                total_copies,
                cover_image_url,
            )
            connection.commit()
        except pyodbc.Error:
            connection.rollback()
            logger.exception("Failed to project BookCreated for %s", book_id)
            raise
        finally:
            connection.close()

    @staticmethod
    def _project_book_created_sync(
        connection: pyodbc.Connection,
        book_id: UUID,
        title: str,
        author: str,
        genre: str,
        isbn: str,
        total_copies: int,
        cover_image_url: str | None = None,
    ) -> None:
        cursor = connection.cursor()
        try:
            cursor.execute(
                """
                INSERT INTO BooksView
                    (BookId, Title, Author, Genre, ISBN, TotalCopies, AvailableCopies, CoverImageUrl)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    str(book_id),
                    title,
                    author,
                    genre,
                    isbn,
                    total_copies,
                    total_copies,
                    cover_image_url,
                ),
            )
        finally:
            cursor.close()

    @staticmethod
    def _project_book_borrowed_sync(
        connection: pyodbc.Connection,
        book_id: UUID,
        copies: int,
    ) -> None:
        cursor = connection.cursor()
        try:
            cursor.execute(
                """
                UPDATE BooksView
                SET AvailableCopies = AvailableCopies - ?
                WHERE BookId = ? AND AvailableCopies >= ?;
                """,
                (copies, str(book_id), copies),
            )
            if cursor.rowcount == 0:
                raise pyodbc.Error(f"Unable to borrow {copies} copies for book {book_id}")
        finally:
            cursor.close()

    @staticmethod
    def _project_book_returned_sync(
        connection: pyodbc.Connection,
        book_id: UUID,
        copies: int,
    ) -> None:
        cursor = connection.cursor()
        try:
            cursor.execute(
                """
                UPDATE BooksView
                SET AvailableCopies = AvailableCopies + ?
                WHERE BookId = ?;
                """,
                (copies, str(book_id)),
            )
            if cursor.rowcount == 0:
                raise pyodbc.Error(f"Unable to return {copies} copies for book {book_id}")
        finally:
            cursor.close()

    @staticmethod
    def _project_book_updated_sync(
        connection: pyodbc.Connection,
        book_id: UUID,
        title: str,
        author: str,
        genre: str,
        isbn: str,
        total_copies: int,
        available_copies: int,
        cover_image_url: str | None,
    ) -> None:
        cursor = connection.cursor()
        try:
            cursor.execute(
                """
                UPDATE BooksView
                SET Title = ?, Author = ?, Genre = ?, ISBN = ?,
                    TotalCopies = ?, AvailableCopies = ?, CoverImageUrl = ?
                WHERE BookId = ?;
                """,
                (
                    title,
                    author,
                    genre,
                    isbn,
                    total_copies,
                    available_copies,
                    cover_image_url,
                    str(book_id),
                ),
            )
            if cursor.rowcount == 0:
                raise pyodbc.Error(f"Book not found for update: {book_id}")
        finally:
            cursor.close()

    @staticmethod
    def _project_book_deleted_sync(connection: pyodbc.Connection, book_id: UUID) -> None:
        cursor = connection.cursor()
        try:
            cursor.execute("DELETE FROM BooksView WHERE BookId = ?;", (str(book_id),))
            if cursor.rowcount == 0:
                raise pyodbc.Error(f"Book not found for delete: {book_id}")
        finally:
            cursor.close()
