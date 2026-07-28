import logging

import pyodbc
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import ValidationError

from backend.auth.dependencies import CurrentUser, get_current_user
from backend.db.schema import ensure_loans_view_exists
from backend.handlers.loan_queries import LoanQueryHandler
from backend.schemas.loan import LoanListResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/queries", tags=["Queries"])
_handler = LoanQueryHandler()


@router.get("/loans", response_model=LoanListResponse)
async def list_loans(
    active_only: bool = Query(default=False, description="Return only active loans"),
    current_user: CurrentUser = Depends(get_current_user),
) -> LoanListResponse:
    try:
        ensure_loans_view_exists()
        user_id = current_user.user_id if current_user.role == "Reader" else None
        loans = await _handler.list_loans(active_only=active_only, user_id=user_id)
    except ValidationError:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Database configuration incomplete")
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc))
    except pyodbc.Error:
        logger.exception("Database error during loan query")
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Database operation failed")
    return LoanListResponse(loans=loans)
