import asyncio
import logging
from uuid import UUID

import pyodbc

from backend.db.connection import get_sync_connection
from backend.db.schema import ensure_branches_schema_exists, ensure_users_view_exists
from backend.handlers.branch_queries import ensure_branch_seed_row_sync
from backend.schemas.user import UserCredentials, UserReadModel

logger = logging.getLogger(__name__)

# Fallback mapping when legacy librarian accounts have no BranchId yet.
_LIBRARIAN_USERNAME_BRANCH_CODES: dict[str, str] = {
    "central_librarian": "CENTRAL",
    "north_librarian": "NORTH",
    "techhub_librarian": "TECHHUB",
}
_DEFAULT_LIBRARIAN_BRANCH_CODE = "CENTRAL"


def _resolve_branch_fields(
    connection: pyodbc.Connection,
    *,
    username: str,
    role: str,
    branch_id: object,
    branch_name: object,
    branch_code: object,
) -> tuple[UUID | None, str | None, str | None]:
    if branch_id is not None:
        return (
            UUID(str(branch_id)),
            str(branch_name) if branch_name is not None else None,
            str(branch_code) if branch_code is not None else None,
        )
    if role != "Librarian":
        return None, None, None

    code = _LIBRARIAN_USERNAME_BRANCH_CODES.get(username.strip().lower())
    if not code:
        # Any librarian without an explicit branch is assigned to Central Branch.
        code = _DEFAULT_LIBRARIAN_BRANCH_CODE

    cursor = connection.cursor()
    try:
        cursor.execute(
            """
            SELECT BranchId, Name, Code
            FROM BranchesView
            WHERE Code = ?;
            """,
            (code,),
        )
        row = cursor.fetchone()
        if row is None:
            # Ensure the default branch row exists so login never leaves branch_id null.
            ensure_branch_seed_row_sync(
                connection,
                "Central Branch",
                _DEFAULT_LIBRARIAN_BRANCH_CODE,
                "1 Library Plaza, Downtown",
            )
            cursor.execute(
                """
                SELECT BranchId, Name, Code
                FROM BranchesView
                WHERE Code = ?;
                """,
                (_DEFAULT_LIBRARIAN_BRANCH_CODE,),
            )
            row = cursor.fetchone()
        if row is None:
            return None, None, None
        resolved_id = UUID(str(row[0]))
        cursor.execute(
            "UPDATE UsersView SET BranchId = ? WHERE Username = ? AND BranchId IS NULL;",
            (str(resolved_id), username),
        )
        connection.commit()
        return resolved_id, str(row[1]), str(row[2])
    finally:
        cursor.close()


class UserQueryHandler:
    """Handles read-side user queries against the UsersView projection."""

    async def get_user_by_username(self, username: str) -> UserCredentials | None:
        return await asyncio.to_thread(_get_user_by_username_sync, username)

    async def list_users(self) -> list[UserReadModel]:
        return await asyncio.to_thread(_list_users_sync)

    async def get_user_by_id(self, user_id: UUID) -> UserReadModel | None:
        return await asyncio.to_thread(_get_user_by_id_sync, user_id)


def _get_user_by_username_sync(username: str) -> UserCredentials | None:
    ensure_users_view_exists()
    ensure_branches_schema_exists()
    connection = get_sync_connection()
    try:
        cursor = connection.cursor()
        try:
            cursor.execute(
                """
                SELECT
                    u.UserId,
                    u.Username,
                    u.PasswordHash,
                    u.Role,
                    u.BranchId,
                    b.Name,
                    b.Code
                FROM UsersView u
                LEFT JOIN BranchesView b ON b.BranchId = u.BranchId
                WHERE u.Username = ?;
                """,
                (username,),
            )
            row = cursor.fetchone()
            if row is None:
                return None
            branch_id, branch_name, branch_code = _resolve_branch_fields(
                connection,
                username=str(row[1]),
                role=str(row[3]),
                branch_id=row[4],
                branch_name=row[5],
                branch_code=row[6],
            )
            return UserCredentials(
                id=UUID(str(row[0])),
                username=str(row[1]),
                password_hash=str(row[2]),
                role=str(row[3]),  # type: ignore[arg-type]
                branch_id=branch_id,
                branch_name=branch_name,
                branch_code=branch_code,
            )
        finally:
            cursor.close()
    finally:
        connection.close()


def _list_users_sync() -> list[UserReadModel]:
    ensure_users_view_exists()
    connection = get_sync_connection()
    try:
        cursor = connection.cursor()
        try:
            cursor.execute(
                """
                SELECT
                    u.UserId,
                    u.Username,
                    u.Role,
                    u.BranchId,
                    b.Name,
                    b.Code
                FROM UsersView u
                LEFT JOIN BranchesView b ON b.BranchId = u.BranchId
                ORDER BY u.Username ASC;
                """
            )
            rows = cursor.fetchall()
            users: list[UserReadModel] = []
            for row in rows:
                username = str(row[1])
                role = str(row[2])
                if role not in {"Reader", "Librarian"}:
                    continue
                lowered = username.strip().lower()
                if not lowered or lowered in {"library", "admin", "system", "guest", "anonymous"}:
                    continue
                if "library" in lowered:
                    continue
                branch_id = UUID(str(row[3])) if row[3] is not None else None
                users.append(
                    UserReadModel(
                        id=UUID(str(row[0])),
                        username=username,
                        role=role,  # type: ignore[arg-type]
                        branch_id=branch_id,
                        branch_name=str(row[4]) if row[4] is not None else None,
                        branch_code=str(row[5]) if row[5] is not None else None,
                    )
                )
            return users
        finally:
            cursor.close()
    finally:
        connection.close()


def _get_user_by_id_sync(user_id: UUID) -> UserReadModel | None:
    ensure_users_view_exists()
    connection = get_sync_connection()
    try:
        cursor = connection.cursor()
        try:
            cursor.execute(
                """
                SELECT
                    u.UserId,
                    u.Username,
                    u.Role,
                    u.BranchId,
                    b.Name,
                    b.Code
                FROM UsersView u
                LEFT JOIN BranchesView b ON b.BranchId = u.BranchId
                WHERE u.UserId = ?;
                """,
                (str(user_id),),
            )
            row = cursor.fetchone()
            if row is None:
                return None
            branch_id = UUID(str(row[3])) if row[3] is not None else None
            return UserReadModel(
                id=UUID(str(row[0])),
                username=str(row[1]),
                role=str(row[2]),  # type: ignore[arg-type]
                branch_id=branch_id,
                branch_name=str(row[4]) if row[4] is not None else None,
                branch_code=str(row[5]) if row[5] is not None else None,
            )
        finally:
            cursor.close()
    finally:
        connection.close()


def _get_user_by_username_for_borrow_sync(username: str) -> UserReadModel | None:
    """Look up a user by username for loan assignment (no password hash)."""
    ensure_users_view_exists()
    connection = get_sync_connection()
    try:
        cursor = connection.cursor()
        try:
            cursor.execute(
                """
                SELECT UserId, Username, Role
                FROM UsersView
                WHERE Username = ?;
                """,
                (username.strip(),),
            )
            row = cursor.fetchone()
            if row is None:
                return None
            return UserReadModel(
                id=UUID(str(row[0])),
                username=str(row[1]),
                role=str(row[2]),  # type: ignore[arg-type]
            )
        finally:
            cursor.close()
    finally:
        connection.close()
