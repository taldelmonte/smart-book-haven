import asyncio
import logging
from typing import Any
from uuid import UUID, uuid4

import pyodbc

from backend.db.connection import get_sync_connection
from backend.event_store.repository import EventStoreRepository
from backend.projections.books import BooksProjection
from backend.schemas.book import CreateBookRequest
from backend.schemas.event import AppendEventResult

logger = logging.getLogger(__name__)

AGGREGATE_TYPE_BOOK = "Book"
EVENT_TYPE_BOOK_CREATED = "BookCreated"


class BookCommandHandler:
    """Handles write-side book commands via the event store."""

    def __init__(
        self,
        event_store: EventStoreRepository | None = None,
        books_projection: BooksProjection | None = None,
    ) -> None:
        self._event_store = event_store or EventStoreRepository()
        self._books_projection = books_projection or BooksProjection()

    async def create_book(self, command: CreateBookRequest) -> AppendEventResult:
        aggregate_id = uuid4()
        event_data: dict[str, Any] = {
            "title": command.title,
            "author": command.author,
            "genre": command.genre,
            "isbn": command.isbn,
            "publication_year": command.publication_year,
            "total_copies": command.total_copies,
            "available_copies": command.total_copies,
        }
        return await asyncio.to_thread(
            _persist_book_created_sync,
            aggregate_id,
            command.title,
            command.author,
            command.genre,
            command.isbn,
            command.publication_year,
            command.total_copies,
            event_data,
        )


def _persist_book_created_sync(
    aggregate_id: UUID,
    title: str,
    author: str,
    genre: str,
    isbn: str,
    publication_year: int,
    total_copies: int,
    event_data: dict[str, Any],
) -> AppendEventResult:
    del publication_year  # Stored in EventData only; not projected to BooksView.
    connection = get_sync_connection()
    try:
        result = EventStoreRepository._append_event_sync(
            connection,
            aggregate_id,
            AGGREGATE_TYPE_BOOK,
            EVENT_TYPE_BOOK_CREATED,
            event_data,
            version=1,
        )
        BooksProjection._project_book_created_sync(
            connection,
            aggregate_id,
            title,
            author,
            genre,
            isbn,
            total_copies,
        )
        connection.commit()
        return result
    except pyodbc.Error:
        connection.rollback()
        raise
    finally:
        connection.close()
