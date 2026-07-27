"""
Seed Smart Book Haven with a diverse catalog via Event Sourcing.

Usage:
    py -3.13 -m backend.scripts.seed_books
"""

from __future__ import annotations

import asyncio
import logging
import sys
from typing import Any
from uuid import UUID

import pyodbc

from backend.db.connection import get_sync_connection
from backend.event_store.repository import EventStoreRepository
from backend.handlers.book_commands import (
    AGGREGATE_TYPE_BOOK,
    EVENT_TYPE_BOOK_CREATED,
    BookCommandHandler,
)
from backend.handlers.book_queries import BookQueryHandler
from backend.projections.books import BooksProjection
from backend.schemas.book import CreateBookRequest
from backend.scripts.book_seed_data import SeedBook, build_seed_catalog

logger = logging.getLogger(__name__)

EVENT_TYPE_BOOK_BORROWED = "BookBorrowed"


async def seed_catalog() -> dict[str, int]:
    handler = BookCommandHandler()
    query_handler = BookQueryHandler()
    existing_books = await query_handler.list_books()
    existing_isbns = {book.isbn for book in existing_books}

    created = 0
    skipped = 0
    borrowed = 0
    failed = 0

    for seed_book in build_seed_catalog():
        if seed_book["isbn"] in existing_isbns:
            skipped += 1
            continue

        command = CreateBookRequest(
            title=seed_book["title"],
            author=seed_book["author"],
            genre=seed_book["genre"],
            isbn=seed_book["isbn"],
            publication_year=seed_book["publication_year"],
            total_copies=seed_book["total_copies"],
        )

        try:
            result = await handler.create_book(command)
        except pyodbc.IntegrityError:
            skipped += 1
            logger.warning("Skipped duplicate ISBN: %s", seed_book["isbn"])
            continue
        except pyodbc.Error:
            failed += 1
            logger.exception("Failed to seed book: %s", seed_book["title"])
            continue

        created += 1
        existing_isbns.add(seed_book["isbn"])

        borrow_count = seed_book["borrowed_copies"]
        if borrow_count > 0:
            try:
                await asyncio.to_thread(
                    _persist_book_borrowed_sync,
                    result.aggregate_id,
                    borrow_count,
                )
                borrowed += 1
            except pyodbc.Error:
                logger.exception(
                    "Book created but borrow projection failed for %s",
                    seed_book["title"],
                )

    total_books = len(await query_handler.list_books())
    return {
        "created": created,
        "skipped": skipped,
        "borrow_events": borrowed,
        "failed": failed,
        "total_in_catalog": total_books,
    }


def _persist_book_borrowed_sync(book_id: UUID, copies: int) -> None:
    event_data: dict[str, Any] = {"book_id": str(book_id), "copies": copies}
    connection = get_sync_connection()
    try:
        EventStoreRepository._append_event_sync(
            connection,
            book_id,
            AGGREGATE_TYPE_BOOK,
            EVENT_TYPE_BOOK_BORROWED,
            event_data,
            version=2,
        )
        BooksProjection._project_book_borrowed_sync(connection, book_id, copies)
        connection.commit()
    except pyodbc.Error:
        connection.rollback()
        raise
    finally:
        connection.close()


async def _main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    summary = await seed_catalog()
    print("Seed completed:")
    for key, value in summary.items():
        print(f"  {key}: {value}")

    if summary["failed"] > 0:
        return 1
    if summary["created"] == 0 and summary["skipped"] == 0:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(_main()))
