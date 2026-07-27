import asyncio
import logging
from uuid import UUID

import pyodbc

from backend.db.connection import get_sync_connection
from backend.schemas.user import UserCredentials, UserReadModel, UserRole

logger = logging.getLogger(__name__)


class UserQueryHandler:
    """Handles read-side user queries against the UsersView projection."""

    async def get_user_by_username(self, username: str) -> UserCredentials | None:
        return await asyncio.to_thread(_get_user_by_username_sync, username)

    async def list_users(self) -> list[UserReadModel]:
        return await asyncio.to_thread(_list_users_sync)

    async def get_user_by_id(self, user_id: UUID) -> UserReadModel | None:
        return await asyncio.to_thread(_get_user_by_id_sync, user_id)


def _get_user_by_username_sync(username: str) -> UserCredentials | None:
    connection = get_sync_connection()
    try:
        cursor = connection.cursor()
        try:
            cursor.execute(
                """
                SELECT UserId, Username, PasswordHash, Role
                FROM UsersView
                WHERE Username = ?;
                """,
                (username,),
            )
            row = cursor.fetchone()
            if row is None:
                return None
            return UserCredentials(
                id=UUID(str(row[0])),
                username=str(row[1]),
                password_hash=str(row[2]),
                role=str(row[3]),  # type: ignore[arg-type]
            )
        finally:
            cursor.close()
    finally:
        connection.close()


def _list_users_sync() -> list[UserReadModel]:
    connection = get_sync_connection()
    try:
        cursor = connection.cursor()
        try:
            cursor.execute(
                """
                SELECT UserId, Username, Role
                FROM UsersView
                ORDER BY Username ASC;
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
                users.append(
                    UserReadModel(
                        id=UUID(str(row[0])),
                        username=username,
                        role=role,  # type: ignore[arg-type]
                    )
                )
            return users
        finally:
            cursor.close()
    finally:
        connection.close()


def _get_user_by_id_sync(user_id: UUID) -> UserReadModel | None:
    connection = get_sync_connection()
    try:
        cursor = connection.cursor()
        try:
            cursor.execute(
                """
                SELECT UserId, Username, Role
                FROM UsersView
                WHERE UserId = ?;
                """,
                (str(user_id),),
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
