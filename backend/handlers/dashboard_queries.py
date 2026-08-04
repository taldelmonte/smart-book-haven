import asyncio
import logging
from datetime import UTC, datetime, timedelta
from uuid import UUID

from backend.db.connection import get_sync_connection
from backend.db.schema import (
    ensure_books_view_cover_column_exists,
    ensure_loans_view_exists,
    ensure_users_view_exists,
)
from backend.handlers.wishlist_queries import _recommendations_sync
from backend.projections.loans import LOAN_PERIOD_DAYS
from backend.schemas.book import ChartSlice
from backend.schemas.dashboard import LibrarianDashboardResponse, ReaderDashboardResponse

logger = logging.getLogger(__name__)


class DashboardQueryHandler:
    async def get_reader_dashboard(self, user_id: UUID) -> ReaderDashboardResponse:
        return await asyncio.to_thread(_get_reader_dashboard_sync, user_id)

    async def get_librarian_dashboard(self) -> LibrarianDashboardResponse:
        return await asyncio.to_thread(_get_librarian_dashboard_sync)


def _get_reader_dashboard_sync(user_id: UUID) -> ReaderDashboardResponse:
    ensure_loans_view_exists()
    ensure_books_view_cover_column_exists()
    connection = get_sync_connection()
    try:
        cursor = connection.cursor()
        try:
            # Aggregates only — no full loan table materialization.
            cursor.execute(
                """
                SELECT
                    SUM(CASE WHEN IsActive = 1 THEN 1 ELSE 0 END) AS ActiveLoans,
                    SUM(CASE WHEN IsActive = 0 THEN 1 ELSE 0 END) AS ReturnedLoans,
                    SUM(
                        CASE
                            WHEN IsActive = 0
                             AND ReturnedAt IS NOT NULL
                             AND ReturnedAt >= ?
                            THEN 1 ELSE 0
                        END
                    ) AS BooksReadThisYear
                FROM LoansView
                WHERE UserId = ?;
                """,
                (datetime(datetime.now(UTC).year, 1, 1, tzinfo=UTC), str(user_id)),
            )
            totals_row = cursor.fetchone()
            active_loans = int(totals_row[0] or 0) if totals_row else 0
            returned_loans = int(totals_row[1] or 0) if totals_row else 0
            books_read_this_year = int(totals_row[2] or 0) if totals_row else 0

            cursor.execute(
                """
                SELECT TOP 1 BorrowedAt, DueDate
                FROM LoansView
                WHERE UserId = ? AND IsActive = 1
                ORDER BY COALESCE(DueDate, DATEADD(day, 60, BorrowedAt)) ASC;
                """,
                (str(user_id),),
            )
            nearest = cursor.fetchone()
            days_until_nearest_due: int | None = None
            if nearest:
                borrowed_at = nearest[0]
                due_date = nearest[1]
                if due_date is None:
                    if isinstance(borrowed_at, datetime):
                        base = borrowed_at if borrowed_at.tzinfo else borrowed_at.replace(tzinfo=UTC)
                    else:
                        base = datetime.now(UTC)
                    due_date = base + timedelta(days=LOAN_PERIOD_DAYS)
                if isinstance(due_date, datetime):
                    due = due_date if due_date.tzinfo else due_date.replace(tzinfo=UTC)
                    days_until_nearest_due = int((due - datetime.now(UTC)).total_seconds() // 86400)

            cursor.execute(
                """
                SELECT b.Genre, COUNT(*) AS LoanCount
                FROM LoansView l
                INNER JOIN BooksView b ON b.BookId = l.BookId
                WHERE l.UserId = ?
                GROUP BY b.Genre
                ORDER BY LoanCount DESC, b.Genre ASC;
                """,
                (str(user_id),),
            )
            genre_distribution = [
                ChartSlice(label=str(row[0]), value=int(row[1])) for row in cursor.fetchall()
            ]
            favorite_genre = genre_distribution[0].label if genre_distribution else None
        finally:
            cursor.close()
    finally:
        connection.close()

    recommendations = [
        book.model_dump(mode="json") for book in _recommendations_sync(user_id, 5)
    ]
    reading_goal = 12
    progress = min(100.0, (books_read_this_year / reading_goal) * 100.0) if reading_goal else 0.0
    return ReaderDashboardResponse(
        active_loans=active_loans,
        returned_loans=returned_loans,
        books_read_this_year=books_read_this_year,
        reading_goal=reading_goal,
        reading_goal_progress=round(progress, 1),
        days_until_nearest_due=days_until_nearest_due,
        favorite_genre=favorite_genre,
        genre_distribution=genre_distribution,
        loan_status_distribution=[
            ChartSlice(label="Active", value=active_loans),
            ChartSlice(label="Returned", value=returned_loans),
        ],
        recommendations=recommendations,
    )


def _get_librarian_dashboard_sync() -> LibrarianDashboardResponse:
    ensure_books_view_cover_column_exists()
    ensure_loans_view_exists()
    ensure_users_view_exists()
    connection = get_sync_connection()
    try:
        cursor = connection.cursor()
        try:
            # Single round-trip of scalar aggregates (no row materialization).
            cursor.execute(
                """
                SELECT
                    (SELECT COUNT(*) FROM BooksView) AS TotalBooks,
                    (SELECT COALESCE(SUM(TotalCopies), 0) FROM BooksView) AS TotalCopies,
                    (SELECT COALESCE(SUM(AvailableCopies), 0) FROM BooksView) AS AvailableCopies,
                    (SELECT COUNT(*) FROM LoansView WHERE IsActive = 1) AS ActiveLoans,
                    (SELECT COUNT(*) FROM UsersView) AS RegisteredUsers;
                """
            )
            books_row = cursor.fetchone()
            total_books = int(books_row[0] or 0) if books_row else 0
            total_copies = int(books_row[1] or 0) if books_row else 0
            available_copies = int(books_row[2] or 0) if books_row else 0
            active_loans = int(books_row[3] or 0) if books_row else 0
            registered_users = int(books_row[4] or 0) if books_row else 0

            cursor.execute(
                """
                SELECT Genre, COUNT(*) AS BookCount
                FROM BooksView
                GROUP BY Genre
                ORDER BY BookCount DESC, Genre ASC;
                """
            )
            genre_distribution = [
                ChartSlice(label=str(row[0]), value=int(row[1])) for row in cursor.fetchall()
            ]

            availability_distribution = [
                ChartSlice(label="Available", value=available_copies),
                ChartSlice(label="Borrowed", value=max(total_copies - available_copies, 0)),
            ]
            return LibrarianDashboardResponse(
                total_books=total_books,
                total_copies=total_copies,
                available_copies=available_copies,
                active_loans=active_loans,
                registered_users=registered_users,
                genre_distribution=genre_distribution,
                availability_distribution=availability_distribution,
            )
        finally:
            cursor.close()
    finally:
        connection.close()
