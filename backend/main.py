from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
import logging
from uuid import uuid4

import pyodbc
from pydantic import ValidationError

from backend.database import persist_book_created
from backend.schemas.book import CreateBookRequest, CreateBookResponse

logger = logging.getLogger(__name__)

# Initialize the central FastAPI Application Gateway
app = FastAPI(
    title="Smart Book Haven API",
    description="The CQRS and Event Sourcing backend core running the intelligent library engine.",
    version="1.0.0",
)

# Enable CORS to allow our PySide6 frontend to connect
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root() -> dict[str, str]:
    """
    Root endpoint serving as a basic health check for the API gateway.[cite: 1]
    """
    return {
        "status": "healthy",
        "system": "Smart Book Haven Core API",
        "architecture": "CQRS & Event Sourcing Ready",
    }


@app.get("/api/books")
async def get_books_placeholder() -> dict[str, list]:
    """
    Placeholder endpoint representing the Query Pathway (Read Operations).[cite: 1]
    """
    return {
        "books": [
            {"id": "mock-uuid-1", "title": "The Hobbit", "author": "J.R.R. Tolkien", "available": 5},
            {"id": "mock-uuid-2", "title": "1984", "author": "George Orwell", "available": 3},
        ]
    }


@app.post("/api/books", status_code=status.HTTP_201_CREATED, response_model=CreateBookResponse)
async def create_book(book: CreateBookRequest) -> CreateBookResponse:
    """
    Command Pathway: append a BookCreated event and project into BooksView.[cite: 1]
    """
    aggregate_id = uuid4()
    try:
        result = await persist_book_created(
            aggregate_id=aggregate_id,
            title=book.title,
            author=book.author,
            genre=book.genre,
            isbn=book.isbn,
            publication_year=book.publication_year,
            total_copies=book.total_copies,
        )
    except ValidationError:
        logger.exception("Database configuration incomplete")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database configuration incomplete",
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
