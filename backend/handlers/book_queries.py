import asyncio
import logging
from uuid import UUID

import pyodbc

from backend.db.connection import get_sync_connection
from backend.db.schema import ensure_books_view_cover_column_exists, ensure_branches_schema_exists
from backend.schemas.book import BookReadModel, BookSearchFilters, ChartSlice
from backend.schemas.branch import BranchStockInfo

logger = logging.getLogger(__name__)


class BookQueryHandler:
    """Handles read-side book queries against the BooksView projection."""

    async def list_books(self, filters: BookSearchFilters | None = None) -> list[BookReadModel]:
        filters = filters or BookSearchFilters()
        return await asyncio.to_thread(_list_books_sync, filters)

    async def list_books_page(
        self,
        filters: BookSearchFilters,
        offset: int,
        limit: int,
    ) -> tuple[list[BookReadModel], int]:
        return await asyncio.to_thread(_list_books_page_sync, filters, offset, limit)

    async def get_statistics(self) -> tuple[list[ChartSlice], list[ChartSlice]]:
        return await asyncio.to_thread(_get_statistics_sync)


def _list_books_sync(filters: BookSearchFilters) -> list[BookReadModel]:
    books, _total = _list_books_page_sync(filters, offset=0, limit=10000)
    return books


def _list_books_page_sync(
    filters: BookSearchFilters,
    offset: int,
    limit: int,
) -> tuple[list[BookReadModel], int]:
    """Load a catalog page and branch stock in a single SQL round-trip (JOIN)."""
    ensure_books_view_cover_column_exists()
    ensure_branches_schema_exists()
    connection = get_sync_connection()
    try:
        where_clause = " WHERE 1 = 1"
        params: list[object] = []
        if filters.title:
            where_clause += " AND LOWER(Title) LIKE LOWER(?)"
            params.append(f"%{filters.title}%")
        if filters.author:
            where_clause += " AND LOWER(Author) LIKE LOWER(?)"
            params.append(f"%{filters.author}%")
        if filters.genre:
            where_clause += " AND LOWER(Genre) LIKE LOWER(?)"
            params.append(f"%{filters.genre}%")

        # One query: page books via CTE, then LEFT JOIN stock + branches (no N+1).
        joined_query = f"""
            WITH PageBooks AS (
                SELECT
                    BookId,
                    Title,
                    Author,
                    Genre,
                    ISBN,
                    TotalCopies,
                    AvailableCopies,
                    CoverImageUrl,
                    COUNT(*) OVER() AS TotalCount
                FROM BooksView
                {where_clause}
                ORDER BY Title ASC
                OFFSET ? ROWS FETCH NEXT ? ROWS ONLY
            )
            SELECT
                p.BookId,
                p.Title,
                p.Author,
                p.Genre,
                p.ISBN,
                p.TotalCopies,
                p.AvailableCopies,
                p.CoverImageUrl,
                p.TotalCount,
                s.BranchId,
                b.Name,
                b.Code,
                s.TotalCopies AS BranchTotalCopies,
                s.AvailableCopies AS BranchAvailableCopies
            FROM PageBooks p
            LEFT JOIN BranchStockView s ON s.BookId = p.BookId
            LEFT JOIN BranchesView b ON b.BranchId = s.BranchId
            ORDER BY p.Title ASC, b.Name ASC;
        """

        cursor = connection.cursor()
        try:
            cursor.execute(joined_query, [*params, offset, limit])
            rows = cursor.fetchall()
        finally:
            cursor.close()
    finally:
        connection.close()

    if not rows:
        return [], 0

    total = int(rows[0][8])
    books_by_id: dict[UUID, BookReadModel] = {}
    stock_by_id: dict[UUID, list[BranchStockInfo]] = {}

    for row in rows:
        book_id = UUID(str(row[0]))
        if book_id not in books_by_id:
            books_by_id[book_id] = BookReadModel(
                id=book_id,
                title=str(row[1]),
                author=str(row[2]),
                genre=str(row[3]),
                isbn=str(row[4]),
                total_copies=int(row[5]),
                available=int(row[6]),
                cover_image_url=str(row[7]) if row[7] is not None else None,
                branch_stock=[],
            )
            stock_by_id[book_id] = []

        if row[9] is not None and row[10] is not None:
            stock_by_id[book_id].append(
                BranchStockInfo(
                    branch_id=UUID(str(row[9])),
                    branch_name=str(row[10]),
                    branch_code=str(row[11]) if row[11] is not None else "",
                    total_copies=int(row[12] or 0),
                    available_copies=int(row[13] or 0),
                )
            )

    books = [
        book.model_copy(update={"branch_stock": stock_by_id.get(book.id, [])})
        for book in books_by_id.values()
    ]
    books.sort(key=lambda item: item.title.lower())
    return books, total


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
        cover_image_url=str(row[7]) if row[7] is not None else None,
    )
