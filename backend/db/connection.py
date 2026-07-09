import asyncio
import logging

import pyodbc

from backend.config import get_settings

logger = logging.getLogger(__name__)


def get_sync_connection() -> pyodbc.Connection:
    connection_string = get_settings().get_connection_string()
    return pyodbc.connect(connection_string, autocommit=False)


async def get_connection() -> pyodbc.Connection:
    return await asyncio.to_thread(get_sync_connection)
