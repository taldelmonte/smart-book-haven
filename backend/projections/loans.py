import logging
from datetime import UTC, datetime
from uuid import UUID

import pyodbc

logger = logging.getLogger(__name__)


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
    ) -> None:
        cursor = connection.cursor()
        try:
            cursor.execute(
                """
                INSERT INTO LoansView (LoanId, BookId, BookTitle, UserId, Username, BorrowedAt, IsActive)
                VALUES (?, ?, ?, ?, ?, ?, 1);
                """,
                (str(loan_id), str(book_id), book_title, str(user_id), username, datetime.now(UTC)),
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
