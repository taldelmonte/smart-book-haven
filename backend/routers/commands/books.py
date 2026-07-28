import logging
from uuid import UUID

import pyodbc
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import ValidationError

from backend.auth.dependencies import CurrentUser, get_current_user, require_librarian
from backend.handlers.book_commands import BookCommandHandler
from backend.handlers.loan_queries import LoanQueryHandler
from backend.schemas.book import BorrowBookRequest, CommandResponse, CreateBookRequest, UpdateBookRequest

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/commands", tags=["Commands"])
_handler = BookCommandHandler()
_loan_query_handler = LoanQueryHandler()


def _command_response(result: object, message: str, loan_id: UUID | None = None) -> CommandResponse:
    from backend.schemas.event import AppendEventResult

    if not isinstance(result, AppendEventResult):
        raise TypeError("Expected AppendEventResult")
    return CommandResponse(
        status="success",
        event_id=result.event_id,
        aggregate_id=result.aggregate_id,
        event_type=result.event_type,
        message=message,
        loan_id=loan_id,
    )


@router.post("/books", status_code=status.HTTP_201_CREATED, response_model=CommandResponse)
async def create_book(
    book: CreateBookRequest,
    _current_user: CurrentUser = Depends(require_librarian),
) -> CommandResponse:
    try:
        result = await _handler.create_book(book)
    except ValidationError:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Database configuration incomplete")
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except pyodbc.IntegrityError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="ISBN already exists")
    except pyodbc.Error:
        logger.exception("Database error during BookCreated")
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Database operation failed")
    return _command_response(result, f"Book '{book.title}' created and event appended.")


@router.put("/books/{book_id}", response_model=CommandResponse)
async def update_book(
    book_id: UUID,
    book: UpdateBookRequest,
    _current_user: CurrentUser = Depends(require_librarian),
) -> CommandResponse:
    try:
        result = await _handler.update_book(book_id, book)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except pyodbc.IntegrityError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="ISBN already exists")
    except pyodbc.Error:
        logger.exception("Database error during BookUpdated")
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Database operation failed")
    return _command_response(result, f"Book '{book.title}' updated.")


@router.delete("/books/{book_id}", response_model=CommandResponse)
async def delete_book(
    book_id: UUID,
    _current_user: CurrentUser = Depends(require_librarian),
) -> CommandResponse:
    try:
        result = await _handler.delete_book(book_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except pyodbc.Error:
        logger.exception("Database error during BookDeleted")
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Database operation failed")
    return _command_response(result, "Book deleted from catalog.")


@router.post("/books/{book_id}/borrow", status_code=status.HTTP_201_CREATED, response_model=CommandResponse)
async def borrow_book(
    book_id: UUID,
    request: BorrowBookRequest,
    current_user: CurrentUser = Depends(get_current_user),
) -> CommandResponse:
    if current_user.role != "Reader":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only Readers can borrow books for themselves",
        )
    if request.user_id != current_user.user_id or request.username != current_user.username:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Readers can only borrow books for their own account",
        )
    try:
        result, loan_id = await _handler.borrow_book(book_id, request)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except pyodbc.Error:
        logger.exception("Database error during BookBorrowed")
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Database operation failed")
    return _command_response(
        result,
        f"Book borrowed by {request.username}.",
        loan_id=loan_id,
    )


@router.post("/loans/{loan_id}/return", response_model=CommandResponse)
async def return_book(
    loan_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
) -> CommandResponse:
    try:
        if current_user.role == "Reader":
            loans = await _loan_query_handler.list_loans(
                active_only=True,
                user_id=current_user.user_id,
            )
            if not any(loan.id == loan_id for loan in loans):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Readers can only return their own active loans",
                )
        result = await _handler.return_book(loan_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except pyodbc.Error:
        logger.exception("Database error during BookReturned")
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Database operation failed")
    return _command_response(result, "Book returned successfully.")
