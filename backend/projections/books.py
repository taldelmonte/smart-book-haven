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
    ) -> None:
        cursor = connection.cursor()
        try:
            cursor.execute(
                """
                INSERT INTO BooksView (BookId, Title, Author, Genre, ISBN, TotalCopies, AvailableCopies)
                VALUES (?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    str(book_id),
                    title,
                    author,
                    genre,
                    isbn,
                    total_copies,
                    total_copies,
                ),
            )
        finally:
            cursor.close()
