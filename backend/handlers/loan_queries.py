import asyncio
import logging
from datetime import UTC, datetime, timedelta
from uuid import UUID

import pyodbc

from backend.db.connection import get_sync_connection
from backend.db.schema import ensure_loans_view_exists
from backend.projections.loans import LOAN_PERIOD_DAYS
from backend.schemas.loan import LoanReadModel

logger = logging.getLogger(__name__)


class LoanQueryHandler:
    """Handles read-side loan queries against the LoansView projection."""

    async def list_loans(
        self,
        active_only: bool = False,
        user_id: UUID | None = None,
    ) -> list[LoanReadModel]:
        ensure_loans_view_exists()
        return await asyncio.to_thread(_list_loans_sync, active_only, user_id)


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
