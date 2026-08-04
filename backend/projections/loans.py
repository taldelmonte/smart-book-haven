import logging
from datetime import UTC, datetime, timedelta
from uuid import UUID

import pyodbc

logger = logging.getLogger(__name__)

LOAN_PERIOD_DAYS = 60


class LoansProjection:
    """Projects loan domain events into the LoansView read model."""

    @staticmethod
    def _project_loan_created_sync(
        connection: pyodbc.Connection,
        loan_id: UUID,
        book_id: UUID,
        book_title: str,
        user_id: UUID,
        username: str,
        borrowed_at: datetime | None = None,
        due_date: datetime | None = None,
        branch_id: UUID | None = None,
    ) -> None:
        borrowed = borrowed_at or datetime.now(UTC)
        due = due_date or (borrowed + timedelta(days=LOAN_PERIOD_DAYS))
        cursor = connection.cursor()
        try:
            cursor.execute(
                """
                INSERT INTO LoansView (
                    LoanId, BookId, BookTitle, UserId, Username, BorrowedAt, DueDate, IsActive, BranchId
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?);
                """,
                (
                    str(loan_id),
                    str(book_id),
                    book_title,
                    str(user_id),
                    username,
                    borrowed,
                    due,
                    str(branch_id) if branch_id is not None else None,
                ),
            )
        finally:
            cursor.close()

    @staticmethod
    def _project_loan_returned_sync(
        connection: pyodbc.Connection,
        loan_id: UUID,
    ) -> None:
        cursor = connection.cursor()
        try:
            cursor.execute(
                """
                UPDATE LoansView
                SET ReturnedAt = ?, IsActive = 0
                WHERE LoanId = ? AND IsActive = 1;
                """,
                (datetime.now(UTC), str(loan_id)),
            )
            if cursor.rowcount == 0:
                raise pyodbc.Error(f"Active loan not found for {loan_id}")
        finally:
            cursor.close()
