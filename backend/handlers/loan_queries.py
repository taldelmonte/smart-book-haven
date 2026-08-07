import asyncio
import logging
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID

import pyodbc

from backend.db.connection import get_sync_connection
from backend.db.schema import ensure_loans_view_exists
from backend.projections.loans import LOAN_PERIOD_DAYS
from backend.schemas.loan import LoanReadModel

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class BookBorrowStats:
    book_id: UUID
    book_title: str
    total_borrows: int
    active_borrows: int
    returned_borrows: int


@dataclass(frozen=True)
class LoanStatsSnapshot:
    total_loans: int
    active_loans: int
    returned_loans: int
    top_books: list[BookBorrowStats]


class LoanQueryHandler:
    """Handles read-side loan queries against the LoansView projection."""

    async def list_loans(
        self,
        active_only: bool = False,
        user_id: UUID | None = None,
    ) -> list[LoanReadModel]:
        ensure_loans_view_exists()
        return await asyncio.to_thread(_list_loans_sync, active_only, user_id)

    async def get_borrow_stats_snapshot(self, top_n: int = 15) -> LoanStatsSnapshot:
        """Aggregated borrow counts for RAG context (no full loan row materialization)."""
        ensure_loans_view_exists()
        return await asyncio.to_thread(_borrow_stats_snapshot_sync, top_n)


def _list_loans_sync(active_only: bool, user_id: UUID | None = None) -> list[LoanReadModel]:
    connection = get_sync_connection()
    try:
        cursor = connection.cursor()
        try:
            query = """
                SELECT LoanId, BookId, BookTitle, UserId, Username,
                       BorrowedAt, DueDate, ReturnedAt, IsActive
                FROM LoansView
                WHERE 1 = 1
            """
            params: list[str] = []
            if active_only:
                query += " AND IsActive = 1"
            if user_id is not None:
                query += " AND UserId = ?"
                params.append(str(user_id))
            query += " ORDER BY BorrowedAt DESC;"

            cursor.execute(query, params)
            rows = cursor.fetchall()
            return [_row_to_loan(row) for row in rows]
        finally:
            cursor.close()
    finally:
        connection.close()


def _borrow_stats_snapshot_sync(top_n: int = 15) -> LoanStatsSnapshot:
    connection = get_sync_connection()
    try:
        cursor = connection.cursor()
        try:
            cursor.execute(
                """
                SELECT
                    COUNT(*) AS TotalLoans,
                    SUM(CASE WHEN IsActive = 1 THEN 1 ELSE 0 END) AS ActiveLoans,
                    SUM(CASE WHEN IsActive = 0 THEN 1 ELSE 0 END) AS ReturnedLoans
                FROM LoansView;
                """
            )
            totals = cursor.fetchone()
            total_loans = int(totals[0] or 0) if totals else 0
            active_loans = int(totals[1] or 0) if totals else 0
            returned_loans = int(totals[2] or 0) if totals else 0

            limit = max(1, min(int(top_n), 50))
            cursor.execute(
                f"""
                SELECT TOP ({limit})
                    BookId,
                    BookTitle,
                    COUNT(*) AS TotalBorrows,
                    SUM(CASE WHEN IsActive = 1 THEN 1 ELSE 0 END) AS ActiveBorrows,
                    SUM(CASE WHEN IsActive = 0 THEN 1 ELSE 0 END) AS ReturnedBorrows
                FROM LoansView
                GROUP BY BookId, BookTitle
                ORDER BY TotalBorrows DESC, BookTitle ASC;
                """
            )
            top_books = [
                BookBorrowStats(
                    book_id=UUID(str(row[0])),
                    book_title=str(row[1]),
                    total_borrows=int(row[2] or 0),
                    active_borrows=int(row[3] or 0),
                    returned_borrows=int(row[4] or 0),
                )
                for row in cursor.fetchall()
            ]
            return LoanStatsSnapshot(
                total_loans=total_loans,
                active_loans=active_loans,
                returned_loans=returned_loans,
                top_books=top_books,
            )
        finally:
            cursor.close()
    finally:
        connection.close()


def _as_datetime(value: object) -> datetime | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=UTC)
    return datetime.fromisoformat(str(value)).replace(tzinfo=UTC)


def _row_to_loan(row: pyodbc.Row) -> LoanReadModel:
    borrowed_at = _as_datetime(row[5]) or datetime.now(UTC)
    due_date = _as_datetime(row[6])
    if due_date is None:
        due_date = borrowed_at + timedelta(days=LOAN_PERIOD_DAYS)

    now = datetime.now(UTC)
    is_active = bool(row[8])
    days_remaining = int((due_date - now).total_seconds() // 86400)
    is_overdue = is_active and days_remaining < 0
    if not is_active:
        status_label = "Returned"
    elif is_overdue:
        status_label = "OVERDUE - Please Return to Branch"
    else:
        status_label = f"{days_remaining} day(s) remaining"

    return LoanReadModel(
        id=UUID(str(row[0])),
        book_id=UUID(str(row[1])),
        book_title=str(row[2]),
        user_id=UUID(str(row[3])),
        username=str(row[4]),
        borrowed_at=borrowed_at,
        due_date=due_date,
        returned_at=_as_datetime(row[7]),
        is_active=is_active,
        days_remaining=days_remaining if is_active else None,
        is_overdue=is_overdue,
        status_label=status_label,
    )
