import logging

import pyodbc
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import ValidationError

from backend.auth.dependencies import CurrentUser, get_current_user, require_librarian
from backend.db.schema import ensure_loans_view_exists, ensure_users_view_exists
from backend.handlers.dashboard_queries import DashboardQueryHandler
from backend.schemas.dashboard import LibrarianDashboardResponse, ReaderDashboardResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/queries/dashboard", tags=["Queries"])
_handler = DashboardQueryHandler()


@router.get("/reader", response_model=ReaderDashboardResponse)
async def get_reader_dashboard(
    current_user: CurrentUser = Depends(get_current_user),
) -> ReaderDashboardResponse:
    try:
        ensure_loans_view_exists()
        return await _handler.get_reader_dashboard(current_user.user_id)
    except ValidationError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database configuration incomplete",
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc))
    except pyodbc.Error:
        logger.exception("Database error during reader dashboard query")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database operation failed",
        )


@router.get("/librarian", response_model=LibrarianDashboardResponse)
async def get_librarian_dashboard(
    _current_user: CurrentUser = Depends(require_librarian),
) -> LibrarianDashboardResponse:
    try:
        ensure_loans_view_exists()
        ensure_users_view_exists()
        return await _handler.get_librarian_dashboard()
    except ValidationError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database configuration incomplete",
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc))
    except pyodbc.Error:
        logger.exception("Database error during librarian dashboard query")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database operation failed",
        )
