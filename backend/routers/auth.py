import logging

import pyodbc
from fastapi import APIRouter, HTTPException, status
from pydantic import ValidationError

from backend.auth.jwt import create_access_token
from backend.auth.passwords import verify_password
from backend.db.schema import ensure_users_view_exists
from backend.handlers.user_commands import UserCommandHandler
from backend.handlers.user_queries import UserQueryHandler
from backend.schemas.user import LoginRequest, RegisterUserRequest, RegisterUserResponse, TokenResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/auth", tags=["Authentication"])
_command_handler = UserCommandHandler()
_query_handler = UserQueryHandler()


@router.post("/register", status_code=status.HTTP_201_CREATED, response_model=RegisterUserResponse)
async def register_user(request: RegisterUserRequest) -> RegisterUserResponse:
    """Register a new user and append a UserRegistered event to the event store."""
    try:
        ensure_users_view_exists()
        result, role = await _command_handler.register_user(request)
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
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username already exists")
    except pyodbc.Error:
        logger.exception("Database error during UserRegistered")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database operation failed",
        )

    access_token = create_access_token(
        result.aggregate_id,
        request.username,
        role,
    )
    return RegisterUserResponse(
        status="success",
        event_id=result.event_id,
        aggregate_id=result.aggregate_id,
        event_type=result.event_type,
        message=f"User '{request.username}' registered successfully.",
        access_token=access_token,
        username=request.username,
        role=role,
    )


@router.post("/login", response_model=TokenResponse)
async def login_user(request: LoginRequest) -> TokenResponse:
    """Authenticate a user against UsersView and return a JWT access token."""
    try:
        ensure_users_view_exists()
        user = await _query_handler.get_user_by_username(request.username)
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
        logger.exception("Database error during user login")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database operation failed",
        )

    if user is None or not verify_password(request.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )

    access_token = create_access_token(
        user.id,
        user.username,
        user.role,
        branch_id=user.branch_id,
        branch_name=user.branch_name,
        branch_code=user.branch_code,
    )
    return TokenResponse(
        access_token=access_token,
        user_id=user.id,
        username=user.username,
        role=user.role,
        branch_id=user.branch_id,
        branch_name=user.branch_name,
        branch_code=user.branch_code,
    )
