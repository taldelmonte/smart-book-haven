import asyncio
import logging
from uuid import UUID

import pyodbc

from backend.db.connection import get_sync_connection
from backend.schemas.book import BookReadModel, BookSearchFilters

logger = logging.getLogger(__name__)


class BookQueryHandler:
    """Handles read-side book queries against the BooksView projection."""

    async def list_books(self, filters: BookSearchFilters | None = None) -> list[BookReadModel]:
        filters = filters or BookSearchFilters()
        return await asyncio.to_thread(_list_books_sync, filters)


def _list_books_sync(filters: BookSearchFilters) -> list[BookReadModel]:
    connection = get_sync_connection()
    try:
        query = """
            SELECT BookId, Title, Author, Genre, ISBN, TotalCopies, AvailableCopies
            FROM BooksView
            WHERE 1 = 1
        """
        params: list[str] = []

        if filters.title:
            query += " AND LOWER(Title) LIKE LOWER(?)"
            params.append(f"%{filters.title}%")
        if filters.author:
            query += " AND LOWER(Author) LIKE LOWER(?)"
            params.append(f"%{filters.author}%")
        if filters.genre:
            query += " AND LOWER(Genre) LIKE LOWER(?)"
            params.append(f"%{filters.genre}%")

        query += " ORDER BY Title ASC;"

        cursor = connection.cursor()
        try:
            cursor.execute(query, params)
            rows = cursor.fetchall()
            return [_row_to_read_model(row) for row in rows]
        finally:
            cursor.close()
    finally:
        connection.close()


def _row_to_read_model(row: pyodbc.Row) -> BookReadModel:
    return BookReadModel(
        id=UUID(str(row[0])),
        title=str(row[1]),
        author=str(row[2]),
        genre=str(row[3]),
        isbn=str(row[4]),
        total_copies=int(row[5]),
        available=int(row[6]),
    )
