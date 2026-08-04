"""
Seed 3 library branches, ~500 copies per branch, and branch librarian accounts.

Usage:
    py -3.13 -m backend.scripts.seed_branches
"""

from __future__ import annotations

import logging
import sys
from uuid import UUID

import pyodbc

from backend.auth.passwords import hash_password
from backend.db.connection import get_sync_connection
from backend.db.schema import (
    ensure_branches_schema_exists,
    ensure_books_view_cover_column_exists,
    ensure_users_view_exists,
)
from backend.event_store.repository import EventStoreRepository
from backend.handlers.branch_queries import ensure_branch_seed_row_sync, upsert_branch_stock_sync
from backend.handlers.user_commands import (
    AGGREGATE_TYPE_USER,
    EVENT_TYPE_USER_REGISTERED,
)
from backend.projections.users import UsersProjection

logger = logging.getLogger(__name__)

BRANCHES: list[tuple[str, str, str]] = [
    ("Central Branch", "CENTRAL", "1 Library Plaza, Downtown"),
    ("North Library", "NORTH", "88 Maple Avenue, North District"),
    ("Tech Hub Branch", "TECHHUB", "42 Innovation Road, Tech Park"),
]

# Branch librarian login credentials (also printed at end of seed run)
LIBRARIANS: list[tuple[str, str, str]] = [
    ("central_librarian", "CentralBranch2026!", "CENTRAL"),
    ("north_librarian", "NorthBranch2026!", "NORTH"),
    ("techhub_librarian", "TechHubBranch2026!", "TECHHUB"),
]

TARGET_COPIES_PER_BRANCH = 500


def seed_branches() -> dict[str, int]:
    ensure_users_view_exists()
    ensure_books_view_cover_column_exists()
    ensure_branches_schema_exists()

    connection = get_sync_connection()
    created_branches = 0
    created_librarians = 0
    stock_rows = 0
    copies_by_branch: dict[str, int] = {}

    try:
        branch_ids: dict[str, UUID] = {}
        for name, code, address in BRANCHES:
            before = _branch_exists(connection, code)
            branch_id = ensure_branch_seed_row_sync(connection, name, code, address)
            branch_ids[code] = branch_id
            if not before:
                created_branches += 1

        for username, password, code in LIBRARIANS:
            if _ensure_librarian(connection, username, password):
                created_librarians += 1
            _link_librarian_to_branch(connection, username, branch_ids[code])

        # Any other Librarian accounts without a branch are linked to Central.
        _link_unassigned_librarians(connection, branch_ids["CENTRAL"])

        books = _list_book_ids(connection)
        if not books:
            logger.warning("No books in BooksView — run seed_books first.")
            connection.commit()
            return {
                "branches": created_branches,
                "librarians": created_librarians,
                "stock_rows": 0,
            }

        for code, branch_id in branch_ids.items():
            book_count = max(len(books), 1)
            base = TARGET_COPIES_PER_BRANCH // book_count
            remainder = TARGET_COPIES_PER_BRANCH % book_count
            total_copies = 0
            for index, (book_id, _catalog_total) in enumerate(books):
                copies = base + (1 if index < remainder else 0)
                copies = max(1, copies)
                available = max(0, copies - (index % 3))
                upsert_branch_stock_sync(connection, branch_id, book_id, copies, available)
                stock_rows += 1
                total_copies += copies
            copies_by_branch[code] = total_copies

        connection.commit()
    except pyodbc.Error:
        connection.rollback()
        logger.exception("Failed to seed branches")
        raise
    finally:
        connection.close()

    for code, total in copies_by_branch.items():
        logger.info("Branch %s stock copies: %s", code, total)

    return {
        "branches": created_branches,
        "librarians": created_librarians,
        "stock_rows": stock_rows,
        **{f"copies_{code.lower()}": total for code, total in copies_by_branch.items()},
    }


def _branch_exists(connection: pyodbc.Connection, code: str) -> bool:
    cursor = connection.cursor()
    try:
        cursor.execute("SELECT 1 FROM BranchesView WHERE Code = ?;", (code,))
        return cursor.fetchone() is not None
    finally:
        cursor.close()


def _list_book_ids(connection: pyodbc.Connection) -> list[tuple[UUID, int]]:
    cursor = connection.cursor()
    try:
        cursor.execute("SELECT BookId, TotalCopies FROM BooksView ORDER BY Title ASC;")
        return [(UUID(str(row[0])), int(row[1])) for row in cursor.fetchall()]
    finally:
        cursor.close()


def _link_librarian_to_branch(
    connection: pyodbc.Connection,
    username: str,
    branch_id: UUID,
) -> None:
    cursor = connection.cursor()
    try:
        cursor.execute(
            """
            UPDATE UsersView
            SET BranchId = ?
            WHERE Username = ? AND Role = 'Librarian';
            """,
            (str(branch_id), username),
        )
    finally:
        cursor.close()


def _link_unassigned_librarians(connection: pyodbc.Connection, central_branch_id: UUID) -> None:
    cursor = connection.cursor()
    try:
        cursor.execute(
            """
            UPDATE UsersView
            SET BranchId = ?
            WHERE Role = 'Librarian' AND BranchId IS NULL;
            """,
            (str(central_branch_id),),
        )
    finally:
        cursor.close()


def _ensure_librarian(connection: pyodbc.Connection, username: str, password: str) -> bool:
    cursor = connection.cursor()
    try:
        cursor.execute("SELECT UserId FROM UsersView WHERE Username = ?;", (username,))
        if cursor.fetchone():
            return False
    finally:
        cursor.close()

    from uuid import uuid4

    user_id = uuid4()
    password_hash = hash_password(password)
    event_data = {
        "username": username,
        "password_hash": password_hash,
        "role": "Librarian",
    }
    EventStoreRepository._append_event_sync(
        connection,
        user_id,
        AGGREGATE_TYPE_USER,
        EVENT_TYPE_USER_REGISTERED,
        event_data,
        version=1,
    )
    UsersProjection._project_user_registered_sync(
        connection,
        user_id,
        username,
        password_hash,
        "Librarian",
    )
    return True


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    try:
        summary = seed_branches()
    except Exception:
        logger.exception("Branch seed failed")
        return 1

    print("Branch seed complete:", summary)
    print()
    print("=== Library Staff Login Credentials ===")
    for username, password, code in LIBRARIANS:
        branch_name = next(name for name, c, _ in BRANCHES if c == code)
        print(f"  {branch_name}")
        print(f"    Username: {username}")
        print(f"    Password: {password}")
        print(f"    Portal:   Library Staff / Admin")
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
