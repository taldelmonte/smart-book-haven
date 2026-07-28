import asyncio
import logging
from uuid import UUID

import pyodbc

from backend.db.connection import get_sync_connection
from backend.schemas.book import BookReadModel, BookSearchFilters, ChartSlice

logger = logging.getLogger(__name__)


class BookQueryHandler:
    """Handles read-side book queries against the BooksView projection."""

    async def list_books(self, filters: BookSearchFilters | None = None) -> list[BookReadModel]:
        filters = filters or BookSearchFilters()
        return await asyncio.to_thread(_list_books_sync, filters)

    async def get_statistics(self) -> tuple[list[ChartSlice], list[ChartSlice]]:
        return await asyncio.to_thread(_get_statistics_sync)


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


def _get_statistics_sync() -> tuple[list[ChartSlice], list[ChartSlice]]:
    connection = get_sync_connection()
    try:
        cursor = connection.cursor()
        try:
            cursor.execute(
                """
                SELECT Genre, COUNT(*) AS BookCount
                FROM BooksView
                GROUP BY Genre
                ORDER BY BookCount DESC, Genre ASC;
                """
            )
            genre_rows = cursor.fetchall()
            genre_distribution = [
                ChartSlice(label=str(row[0]), value=int(row[1])) for row in genre_rows
            ]

            cursor.execute(
                """
                SELECT
                    CASE
                        WHEN AvailableCopies > 0 THEN 'Available'
                        ELSE 'Unavailable'
                    END AS AvailabilityStatus,
                    COUNT(*) AS BookCount
                FROM BooksView
                GROUP BY
                    CASE
                        WHEN AvailableCopies > 0 THEN 'Available'
                        ELSE 'Unavailable'
                    END
                ORDER BY AvailabilityStatus ASC;
                """
            )
            availability_rows = cursor.fetchall()
            availability_distribution = [
                ChartSlice(label=str(row[0]), value=int(row[1])) for row in availability_rows
            ]
            return genre_distribution, availability_distribution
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
