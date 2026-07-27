import asyncio
import logging
from typing import Any
from uuid import UUID, uuid4

import pyodbc

from backend.auth.passwords import hash_password
from backend.db.connection import get_sync_connection
from backend.event_store.repository import EventStoreRepository
from backend.projections.users import UsersProjection
from backend.schemas.event import AppendEventResult
from backend.schemas.user import RegisterUserRequest, UserRole

logger = logging.getLogger(__name__)

AGGREGATE_TYPE_USER = "User"
EVENT_TYPE_USER_REGISTERED = "UserRegistered"


class UserCommandHandler:
    """Handles write-side user commands via the event store."""

    def __init__(
        self,
        event_store: EventStoreRepository | None = None,
        users_projection: UsersProjection | None = None,
    ) -> None:
        self._event_store = event_store or EventStoreRepository()
        self._users_projection = users_projection or UsersProjection()

    async def register_user(self, command: RegisterUserRequest) -> tuple[AppendEventResult, UserRole]:
        aggregate_id = uuid4()
        password_hash = hash_password(command.password)
        event_data: dict[str, Any] = {
            "username": command.username,
            "password_hash": password_hash,
            "role": command.role,
        }
        result = await asyncio.to_thread(
            _persist_user_registered_sync,
            aggregate_id,
            command.username,
            password_hash,
            command.role,
            event_data,
        )
        return result, command.role


def _persist_user_registered_sync(
    aggregate_id: UUID,
    username: str,
    password_hash: str,
    role: UserRole,
    event_data: dict[str, Any],
) -> AppendEventResult:
    connection = get_sync_connection()
    try:
        result = EventStoreRepository._append_event_sync(
            connection,
            aggregate_id,
            AGGREGATE_TYPE_USER,
            EVENT_TYPE_USER_REGISTERED,
            event_data,
            version=1,
        )
        UsersProjection._project_user_registered_sync(
            connection,
            aggregate_id,
            username,
            password_hash,
            role,
        )
        connection.commit()
        return result
    except pyodbc.Error:
        connection.rollback()
        raise
    finally:
        connection.close()
