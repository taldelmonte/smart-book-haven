import logging

import pyodbc
from fastapi import APIRouter, HTTPException, status
from pydantic import ValidationError

from backend.handlers.book_commands import BookCommandHandler
from backend.schemas.book import CreateBookRequest, CreateBookResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/commands", tags=["Commands"])
_handler = BookCommandHandler()


@router.post("/books", status_code=status.HTTP_201_CREATED, response_model=CreateBookResponse)
async def create_book(book: CreateBookRequest) -> CreateBookResponse:
    """Command pathway: append BookCreated event and project into BooksView."""
    try:
        result = await _handler.create_book(book)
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
    except pyodbc.IntegrityError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="ISBN already exists")
    except pyodbc.Error:
        logger.exception("Database error during BookCreated")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database operation failed",
        )

    return CreateBookResponse(
        status="success",
        event_id=result.event_id,
        aggregate_id=result.aggregate_id,
        event_type=result.event_type,
        message=f"Book '{book.title}' created and event appended.",
    )
