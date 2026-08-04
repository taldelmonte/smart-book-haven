import asyncio
import logging
from uuid import UUID, uuid4

import pyodbc

from backend.db.connection import get_sync_connection
from backend.db.schema import ensure_branches_schema_exists, ensure_books_view_cover_column_exists
from backend.schemas.book import BookReadModel
from backend.schemas.branch import WishlistItemReadModel

logger = logging.getLogger(__name__)


class WishlistQueryHandler:
    async def list_wishlist(self, user_id: UUID) -> list[WishlistItemReadModel]:
        ensure_branches_schema_exists()
        ensure_books_view_cover_column_exists()
        return await asyncio.to_thread(_list_wishlist_sync, user_id)

    async def wishlist_book_ids(self, user_id: UUID) -> set[UUID]:
        ensure_branches_schema_exists()
        return await asyncio.to_thread(_wishlist_ids_sync, user_id)

    async def toggle_wishlist(self, user_id: UUID, book_id: UUID) -> bool:
        ensure_branches_schema_exists()
        return await asyncio.to_thread(_toggle_wishlist_sync, user_id, book_id)

    async def recommendations(self, user_id: UUID, limit: int = 8) -> list[BookReadModel]:
        ensure_branches_schema_exists()
        ensure_books_view_cover_column_exists()
        return await asyncio.to_thread(_recommendations_sync, user_id, limit)


def _list_wishlist_sync(user_id: UUID) -> list[WishlistItemReadModel]:
    connection = get_sync_connection()
    try:
        cursor = connection.cursor()
        try:
            cursor.execute(
                """
                SELECT w.WishlistItemId, w.BookId, b.Title, b.Author, b.Genre, b.CoverImageUrl
                FROM WishlistView w
                INNER JOIN BooksView b ON b.BookId = w.BookId
                WHERE w.UserId = ?
                ORDER BY w.CreatedAt DESC;
                """,
                (str(user_id),),
            )
            return [
                WishlistItemReadModel(
                    id=UUID(str(row[0])),
                    book_id=UUID(str(row[1])),
                    title=str(row[2]),
                    author=str(row[3]),
                    genre=str(row[4]),
                    cover_image_url=str(row[5]) if row[5] is not None else None,
                )
                for row in cursor.fetchall()
            ]
        finally:
            cursor.close()
    finally:
        connection.close()


def _wishlist_ids_sync(user_id: UUID) -> set[UUID]:
    connection = get_sync_connection()
    try:
        cursor = connection.cursor()
        try:
            cursor.execute(
                "SELECT BookId FROM WishlistView WHERE UserId = ?;",
                (str(user_id),),
            )
            return {UUID(str(row[0])) for row in cursor.fetchall()}
        finally:
            cursor.close()
    finally:
        connection.close()


def _toggle_wishlist_sync(user_id: UUID, book_id: UUID) -> bool:
    connection = get_sync_connection()
    try:
        cursor = connection.cursor()
        try:
            cursor.execute(
                """
                SELECT WishlistItemId FROM WishlistView
                WHERE UserId = ? AND BookId = ?;
                """,
                (str(user_id), str(book_id)),
            )
            existing = cursor.fetchone()
            if existing:
                cursor.execute(
                    "DELETE FROM WishlistView WHERE WishlistItemId = ?;",
                    (str(existing[0]),),
                )
                connection.commit()
                return False
            cursor.execute(
                """
                INSERT INTO WishlistView (WishlistItemId, UserId, BookId, CreatedAt)
                VALUES (?, ?, ?, GETDATE());
                """,
                (str(uuid4()), str(user_id), str(book_id)),
            )
            connection.commit()
            return True
        finally:
            cursor.close()
    except pyodbc.Error:
        connection.rollback()
        raise
    finally:
        connection.close()


def _recommendations_sync(user_id: UUID, limit: int) -> list[BookReadModel]:
    from backend.handlers.book_queries import _row_to_read_model

    connection = get_sync_connection()
    try:
        cursor = connection.cursor()
        try:
            cursor.execute(
                """
                SELECT TOP 1 b.Genre
                FROM LoansView l
                INNER JOIN BooksView b ON b.BookId = l.BookId
                WHERE l.UserId = ?
                GROUP BY b.Genre
                ORDER BY COUNT(*) DESC;
                """,
                (str(user_id),),
            )
            genre_row = cursor.fetchone()
            favorite_genre = str(genre_row[0]) if genre_row else None

            limit = max(1, min(int(limit), 24))
            if favorite_genre:
                cursor.execute(
                    f"""
                    SELECT TOP {limit} BookId, Title, Author, Genre, ISBN, TotalCopies, AvailableCopies, CoverImageUrl
                    FROM BooksView
                    WHERE Genre = ?
                      AND BookId NOT IN (
                          SELECT BookId FROM LoansView WHERE UserId = ? AND IsActive = 1
                      )
                      AND BookId NOT IN (
                          SELECT BookId FROM WishlistView WHERE UserId = ?
                      )
                    ORDER BY AvailableCopies DESC, Title ASC;
                    """,
                    (favorite_genre, str(user_id), str(user_id)),
                )
            else:
                cursor.execute(
                    f"""
                    SELECT TOP {limit} BookId, Title, Author, Genre, ISBN, TotalCopies, AvailableCopies, CoverImageUrl
                    FROM BooksView
                    WHERE AvailableCopies > 0
                    ORDER BY AvailableCopies DESC, Title ASC;
                    """
                )
            return [_row_to_read_model(row) for row in cursor.fetchall()]
        finally:
            cursor.close()
    finally:
        connection.close()
