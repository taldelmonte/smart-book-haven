import asyncio
from uuid import UUID

from backend.db.connection import get_sync_connection
from backend.db.schema import ensure_books_view_cover_column_exists
from backend.schemas.book import ChartSlice
from backend.schemas.dashboard import LibrarianDashboardResponse, ReaderDashboardResponse


class DashboardQueryHandler:
    async def get_reader_dashboard(self, user_id: UUID) -> ReaderDashboardResponse:
        return await asyncio.to_thread(_get_reader_dashboard_sync, user_id)

    async def get_librarian_dashboard(self) -> LibrarianDashboardResponse:
        return await asyncio.to_thread(_get_librarian_dashboard_sync)


def _get_reader_dashboard_sync(user_id: UUID) -> ReaderDashboardResponse:
    connection = get_sync_connection()
    try:
        cursor = connection.cursor()
        try:
            cursor.execute(
                """
                SELECT
                    SUM(CASE WHEN IsActive = 1 THEN 1 ELSE 0 END) AS ActiveLoans,
                    SUM(CASE WHEN IsActive = 0 THEN 1 ELSE 0 END) AS ReturnedLoans
                FROM LoansView
                WHERE UserId = ?;
                """,
                (str(user_id),),
            )
            totals_row = cursor.fetchone()
            active_loans = int(totals_row[0] or 0) if totals_row else 0
            returned_loans = int(totals_row[1] or 0) if totals_row else 0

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
            genre_rows = cursor.fetchall()
            genre_distribution = [
                ChartSlice(label=str(row[0]), value=int(row[1])) for row in genre_rows
            ]
            favorite_genre = genre_distribution[0].label if genre_distribution else None
            return ReaderDashboardResponse(
                active_loans=active_loans,
                returned_loans=returned_loans,
                favorite_genre=favorite_genre,
                genre_distribution=genre_distribution,
                loan_status_distribution=[
                    ChartSlice(label="Active", value=active_loans),
                    ChartSlice(label="Returned", value=returned_loans),
                ],
            )
        finally:
            cursor.close()
    finally:
        connection.close()


def _get_librarian_dashboard_sync() -> LibrarianDashboardResponse:
    ensure_books_view_cover_column_exists()
    connection = get_sync_connection()
    try:
        cursor = connection.cursor()
        try:
            cursor.execute(
                """
                SELECT
                    COUNT(*) AS TotalBooks,
                    COALESCE(SUM(TotalCopies), 0) AS TotalCopies,
                    COALESCE(SUM(AvailableCopies), 0) AS AvailableCopies
                FROM BooksView;
                """
            )
            books_row = cursor.fetchone()
            total_books = int(books_row[0] or 0) if books_row else 0
            total_copies = int(books_row[1] or 0) if books_row else 0
            available_copies = int(books_row[2] or 0) if books_row else 0

            cursor.execute("SELECT COUNT(*) FROM LoansView WHERE IsActive = 1;")
            active_row = cursor.fetchone()
            active_loans = int(active_row[0] or 0) if active_row else 0

            cursor.execute("SELECT COUNT(*) FROM UsersView;")
            users_row = cursor.fetchone()
            registered_users = int(users_row[0] or 0) if users_row else 0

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
