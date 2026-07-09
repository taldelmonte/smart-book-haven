import logging

import pyodbc
from fastapi import APIRouter, HTTPException, Query, status
from pydantic import ValidationError

from backend.handlers.book_queries import BookQueryHandler
from backend.schemas.book import BookListResponse, BookSearchFilters

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/queries", tags=["Queries"])
_handler = BookQueryHandler()


@router.get("/books", response_model=BookListResponse)
async def list_books(
    title: str | None = Query(default=None, description="Partial match on book title"),
    author: str | None = Query(default=None, description="Partial match on author name"),
    genre: str | None = Query(default=None, description="Partial match on genre"),
) -> BookListResponse:
    """Query pathway: read catalog from the BooksView projection."""
    filters = BookSearchFilters(title=title, author=author, genre=genre)
    try:
        books = await _handler.list_books(filters)
    except ValidationError:
        logger.exception("Database configuration incomplete")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database configuration incomplete",
        )
    except ValueError as exc:
        logger.exception("Database configuration incomplete")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        )
    except pyodbc.Error:
        logger.exception("Database error during book catalog query")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database operation failed",
        )

    return BookListResponse(books=books)
