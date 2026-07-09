import asyncio
import json
import logging
from typing import Any
from uuid import UUID

import pyodbc

from backend.db.connection import get_connection
from backend.schemas.event import AppendEventResult

logger = logging.getLogger(__name__)


class EventStoreRepository:
    """Append-only event store backed by the Events table on Somee.com."""

    async def append_event(
        self,
        aggregate_id: UUID,
        aggregate_type: str,
        event_type: str,
        event_data: dict[str, Any],
        version: int,
    ) -> AppendEventResult:
        connection = await get_connection()
        try:
            result = await asyncio.to_thread(
                self._append_event_sync,
                connection,
                aggregate_id,
                aggregate_type,
                event_type,
                event_data,
                version,
            )
            connection.commit()
            return result
        except pyodbc.Error:
            connection.rollback()
            logger.exception("Failed to append event %s for aggregate %s", event_type, aggregate_id)
            raise
        finally:
            connection.close()

    async def get_next_version(self, aggregate_id: UUID) -> int:
        connection = await get_connection()
        try:
            return await asyncio.to_thread(self._get_next_version_sync, connection, aggregate_id)
        finally:
            connection.close()

    @staticmethod
    def _append_event_sync(
        connection: pyodbc.Connection,
        aggregate_id: UUID,
        aggregate_type: str,
        event_type: str,
        event_data: dict[str, Any],
        version: int,
    ) -> AppendEventResult:
        event_data_json = json.dumps(event_data, ensure_ascii=False)
        cursor = connection.cursor()
        try:
            cursor.execute(
                """
                INSERT INTO Events (AggregateId, AggregateType, EventType, EventData, Version)
                OUTPUT INSERTED.EventId
                VALUES (?, ?, ?, ?, ?);
                """,
                (
                    str(aggregate_id),
                    aggregate_type,
                    event_type,
                    event_data_json,
                    version,
                ),
            )
            row = cursor.fetchone()
            if row is None or row[0] is None:
                raise pyodbc.Error("Failed to retrieve EventId after insert.")
            return AppendEventResult(
                event_id=int(row[0]),
                aggregate_id=aggregate_id,
                event_type=event_type,
                version=version,
            )
        finally:
            cursor.close()

    @staticmethod
    def _get_next_version_sync(connection: pyodbc.Connection, aggregate_id: UUID) -> int:
        cursor = connection.cursor()
        try:
            cursor.execute(
                "SELECT MAX(Version) FROM Events WHERE AggregateId = ?;",
                (str(aggregate_id),),
            )
            row = cursor.fetchone()
            current_version = row[0] if row and row[0] is not None else 0
            return current_version + 1
        finally:
            cursor.close()
