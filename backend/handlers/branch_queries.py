import asyncio
import logging
from uuid import UUID, uuid4

import pyodbc

from backend.db.connection import get_sync_connection
from backend.db.schema import ensure_branches_schema_exists
from backend.schemas.branch import BranchReadModel, BranchStockInfo

logger = logging.getLogger(__name__)


class BranchQueryHandler:
    async def list_branches(self) -> list[BranchReadModel]:
        ensure_branches_schema_exists()
        return await asyncio.to_thread(_list_branches_sync)

    async def stock_for_books(self, book_ids: list[UUID]) -> dict[UUID, list[BranchStockInfo]]:
        ensure_branches_schema_exists()
        if not book_ids:
            return {}
        return await asyncio.to_thread(_stock_for_books_sync, book_ids)


def _list_branches_sync() -> list[BranchReadModel]:
    connection = get_sync_connection()
    try:
        cursor = connection.cursor()
        try:
            cursor.execute(
                """
                SELECT BranchId, Name, Code, Address, IsActive
                FROM BranchesView
                WHERE IsActive = 1
                ORDER BY Name ASC;
                """
            )
            return [
                BranchReadModel(
                    id=UUID(str(row[0])),
                    name=str(row[1]),
                    code=str(row[2]),
                    address=str(row[3]) if row[3] is not None else None,
                    is_active=bool(row[4]),
                )
                for row in cursor.fetchall()
            ]
        finally:
            cursor.close()
    finally:
        connection.close()


def _stock_for_books_sync(book_ids: list[UUID]) -> dict[UUID, list[BranchStockInfo]]:
    connection = get_sync_connection()
    try:
        cursor = connection.cursor()
        try:
            placeholders = ",".join("?" for _ in book_ids)
            cursor.execute(
                f"""
                SELECT s.BookId, s.BranchId, b.Name, b.Code, s.TotalCopies, s.AvailableCopies
                FROM BranchStockView s
                INNER JOIN BranchesView b ON b.BranchId = s.BranchId
                WHERE s.BookId IN ({placeholders})
                ORDER BY b.Name ASC;
                """,
                [str(book_id) for book_id in book_ids],
            )
            result: dict[UUID, list[BranchStockInfo]] = {book_id: [] for book_id in book_ids}
            for row in cursor.fetchall():
                book_id = UUID(str(row[0]))
                result.setdefault(book_id, []).append(
                    BranchStockInfo(
                        branch_id=UUID(str(row[1])),
                        branch_name=str(row[2]),
                        branch_code=str(row[3]),
                        total_copies=int(row[4]),
                        available_copies=int(row[5]),
                    )
                )
            return result
        finally:
            cursor.close()
    finally:
        connection.close()


def upsert_branch_stock_sync(
    connection: pyodbc.Connection,
    branch_id: UUID,
    book_id: UUID,
    total_copies: int,
    available_copies: int,
) -> None:
    cursor = connection.cursor()
    try:
        cursor.execute(
            """
            MERGE BranchStockView AS target
            USING (SELECT ? AS BranchId, ? AS BookId) AS source
            ON target.BranchId = source.BranchId AND target.BookId = source.BookId
            WHEN MATCHED THEN
                UPDATE SET TotalCopies = ?, AvailableCopies = ?
            WHEN NOT MATCHED THEN
                INSERT (BranchId, BookId, TotalCopies, AvailableCopies)
                VALUES (?, ?, ?, ?);
            """,
            (
                str(branch_id),
                str(book_id),
                total_copies,
                available_copies,
                str(branch_id),
                str(book_id),
                total_copies,
                available_copies,
            ),
        )
    finally:
        cursor.close()


def ensure_branch_seed_row_sync(
    connection: pyodbc.Connection,
    name: str,
    code: str,
    address: str,
) -> UUID:
    cursor = connection.cursor()
    try:
        cursor.execute(
            "SELECT BranchId FROM BranchesView WHERE Code = ?;",
            (code,),
        )
        row = cursor.fetchone()
        if row:
            return UUID(str(row[0]))
        branch_id = uuid4()
        cursor.execute(
            """
            INSERT INTO BranchesView (BranchId, Name, Code, Address, IsActive)
            VALUES (?, ?, ?, ?, 1);
            """,
            (str(branch_id), name, code, address),
        )
        return branch_id
    finally:
        cursor.close()
