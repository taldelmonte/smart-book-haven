import logging
from uuid import UUID

import pyodbc

logger = logging.getLogger(__name__)


class UsersProjection:
    """Projects user domain events into the UsersView read model."""

    @staticmethod
    def _project_user_registered_sync(
        connection: pyodbc.Connection,
        user_id: UUID,
        username: str,
        password_hash: str,
        role: str,
    ) -> None:
        cursor = connection.cursor()
        try:
            cursor.execute(
                """
                INSERT INTO UsersView (UserId, Username, PasswordHash, Role)
                VALUES (?, ?, ?, ?);
                """,
                (str(user_id), username, password_hash, role),
            )
        finally:
            cursor.close()
