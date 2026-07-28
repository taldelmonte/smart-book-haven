import asyncio
import logging
from datetime import datetime
from uuid import UUID

import pyodbc

from backend.db.connection import get_sync_connection
from backend.schemas.loan import LoanReadModel

logger = logging.getLogger(__name__)


class LoanQueryHandler:
    """Handles read-side loan queries against the LoansView projection."""

    async def list_loans(
        self,
        active_only: bool = False,
        user_id: UUID | None = None,
    ) -> list[LoanReadModel]:
        return await asyncio.to_thread(_list_loans_sync, active_only, user_id)


def _list_loans_sync(active_only: bool, user_id: UUID | None = None) -> list[LoanReadModel]:
    connection = get_sync_connection()
    try:
        cursor = connection.cursor()
        try:
            query = """
                SELECT LoanId, BookId, BookTitle, UserId, Username, BorrowedAt, ReturnedAt, IsActive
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


def _row_to_loan(row: pyodbc.Row) -> LoanReadModel:
    return LoanReadModel(
        id=UUID(str(row[0])),
        book_id=UUID(str(row[1])),
        book_title=str(row[2]),
        user_id=UUID(str(row[3])),
        username=str(row[4]),
        borrowed_at=row[5] if isinstance(row[5], datetime) else datetime.fromisoformat(str(row[5])),
        returned_at=row[6] if row[6] is None or isinstance(row[6], datetime) else datetime.fromisoformat(str(row[6])),
        is_active=bool(row[7]),
    )
