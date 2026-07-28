import logging

import pyodbc
from fastapi import APIRouter, HTTPException, Query, status
from pydantic import ValidationError

from backend.handlers.book_queries import BookQueryHandler
from backend.schemas.book import BookListResponse, BookSearchFilters, BookStatisticsResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/queries", tags=["Queries"])
alias_router = APIRouter(prefix="/api", tags=["Queries"])
_handler = BookQueryHandler()


async def _list_books_impl(
    title: str | None,
    author: str | None,
    genre: str | None,
    offset: int,
    limit: int,
) -> BookListResponse:
    """Shared query pathway: read catalog from the BooksView projection."""
    filters = BookSearchFilters(title=title, author=author, genre=genre)
    try:
        books, total = await _handler.list_books_page(filters, offset=offset, limit=limit)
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

    return BookListResponse(books=books, total=total, offset=offset, limit=limit)


async def _get_statistics_impl() -> BookStatisticsResponse:
    try:
        genre_distribution, availability_distribution = await _handler.get_statistics()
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
        logger.exception("Database error during book statistics query")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database operation failed",
        )

    return BookStatisticsResponse(
        genre_distribution=genre_distribution,
        availability_distribution=availability_distribution,
    )


@router.get("/books/statistics", response_model=BookStatisticsResponse)
async def get_book_statistics() -> BookStatisticsResponse:
    """Query pathway: aggregated chart data from BooksView."""
    return await _get_statistics_impl()


@router.get("/books", response_model=BookListResponse)
async def list_books(
    title: str | None = Query(default=None, description="Partial match on book title"),
    author: str | None = Query(default=None, description="Partial match on author name"),
    genre: str | None = Query(default=None, description="Partial match on genre"),
    offset: int = Query(default=0, ge=0, description="Zero-based result offset"),
    limit: int = Query(default=24, ge=1, le=100, description="Maximum books to return"),
) -> BookListResponse:
    """Query pathway: read catalog from the BooksView projection."""
    return await _list_books_impl(
        title=title,
        author=author,
        genre=genre,
        offset=offset,
        limit=limit,
    )


@alias_router.get("/books", response_model=BookListResponse)
async def list_books_alias(
    title: str | None = Query(default=None, description="Partial match on book title"),
    author: str | None = Query(default=None, description="Partial match on author name"),
    genre: str | None = Query(default=None, description="Partial match on genre"),
    offset: int = Query(default=0, ge=0, description="Zero-based result offset"),
    limit: int = Query(default=24, ge=1, le=100, description="Maximum books to return"),
) -> BookListResponse:
    """Alias for GET /api/books — same BooksView query as /api/queries/books."""
    return await _list_books_impl(
        title=title,
        author=author,
        genre=genre,
        offset=offset,
        limit=limit,
    )
