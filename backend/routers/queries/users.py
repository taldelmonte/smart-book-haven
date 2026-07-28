import logging

import pyodbc
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import ValidationError

from backend.auth.dependencies import CurrentUser, require_librarian
from backend.db.schema import ensure_users_view_exists
from backend.handlers.user_queries import UserQueryHandler
from backend.schemas.user import UserListResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/queries", tags=["Queries"])
_handler = UserQueryHandler()


@router.get("/users", response_model=UserListResponse)
async def list_users(
    _current_user: CurrentUser = Depends(require_librarian),
) -> UserListResponse:
    try:
        ensure_users_view_exists()
        users = await _handler.list_users()
    except ValidationError:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Database configuration incomplete")
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc))
    except pyodbc.Error:
        logger.exception("Database error during users query")
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Database operation failed")
    return UserListResponse(users=users)
