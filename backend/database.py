import asyncio
import json
import logging
from typing import Any
from uuid import UUID

import pyodbc

from backend.config import get_settings
from backend.schemas.event import AppendEventResult

logger = logging.getLogger(__name__)

AGGREGATE_TYPE_BOOK = "Book"
EVENT_TYPE_BOOK_CREATED = "BookCreated"


def _get_connection() -> pyodbc.Connection:
    connection_string = get_settings().get_connection_string()
    connection = pyodbc.connect(connection_string, autocommit=False)
    return connection


async def get_connection() -> pyodbc.Connection:
    return await asyncio.to_thread(_get_connection)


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


def _project_book_created_sync(
    connection: pyodbc.Connection,
    book_id: UUID,
    title: str,
    author: str,
    genre: str,
    isbn: str,
    total_copies: int,
) -> None:
    cursor = connection.cursor()
    try:
        cursor.execute(
            """
            INSERT INTO BooksView (BookId, Title, Author, Genre, ISBN, TotalCopies, AvailableCopies)
            VALUES (?, ?, ?, ?, ?, ?, ?);
            """,
            (
                str(book_id),
                title,
                author,
                genre,
                isbn,
                total_copies,
                total_copies,
            ),
        )
    finally:
        cursor.close()


def _get_next_event_version_sync(
    connection: pyodbc.Connection,
    aggregate_id: UUID,
) -> int:
    """Return the next version number for an aggregate (stub for future borrow/return events)."""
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


def _persist_book_created_sync(
    aggregate_id: UUID,
    title: str,
    author: str,
    genre: str,
    isbn: str,
    publication_year: int,
    total_copies: int,
) -> AppendEventResult:
    event_data: dict[str, Any] = {
        "title": title,
        "author": author,
        "genre": genre,
        "isbn": isbn,
        "publication_year": publication_year,
        "total_copies": total_copies,
        "available_copies": total_copies,
    }
    connection = _get_connection()
    try:
        result = _append_event_sync(
            connection=connection,
            aggregate_id=aggregate_id,
            aggregate_type=AGGREGATE_TYPE_BOOK,
            event_type=EVENT_TYPE_BOOK_CREATED,
            event_data=event_data,
            version=1,
        )
        _project_book_created_sync(
            connection=connection,
            book_id=aggregate_id,
            title=title,
            author=author,
            genre=genre,
            isbn=isbn,
            total_copies=total_copies,
        )
        connection.commit()
        return result
    except pyodbc.Error:
        connection.rollback()
        raise
    finally:
        connection.close()


async def append_event(
    aggregate_id: UUID,
    aggregate_type: str,
    event_type: str,
    event_data: dict[str, Any],
    version: int,
) -> AppendEventResult:
    connection = await get_connection()
    try:
        result = await asyncio.to_thread(
            _append_event_sync,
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
        raise
    finally:
        connection.close()


async def project_book_created(
    book_id: UUID,
    title: str,
    author: str,
    genre: str,
    isbn: str,
    total_copies: int,
) -> None:
    connection = await get_connection()
    try:
        await asyncio.to_thread(
            _project_book_created_sync,
            connection,
            book_id,
            title,
            author,
            genre,
            isbn,
            total_copies,
        )
        connection.commit()
    except pyodbc.Error:
        connection.rollback()
        raise
    finally:
        connection.close()


async def persist_book_created(
    aggregate_id: UUID,
    title: str,
    author: str,
    genre: str,
    isbn: str,
    publication_year: int,
    total_copies: int,
) -> AppendEventResult:
    return await asyncio.to_thread(
        _persist_book_created_sync,
        aggregate_id,
        title,
        author,
        genre,
        isbn,
        publication_year,
        total_copies,
    )
