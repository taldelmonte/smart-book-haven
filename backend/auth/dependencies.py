from dataclasses import dataclass
from uuid import UUID

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from backend.auth.jwt import decode_access_token
from backend.schemas.user import UserRole

_bearer_scheme = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class CurrentUser:
    user_id: UUID
    username: str
    role: UserRole
    branch_id: UUID | None = None
    branch_name: str | None = None
    branch_code: str | None = None


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
) -> CurrentUser:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )
    try:
        payload = decode_access_token(credentials.credentials)
        role = str(payload.get("role", ""))
        if role not in {"Reader", "Librarian"}:
            raise ValueError("Invalid role")
        raw_branch_id = payload.get("branch_id")
        branch_id = UUID(str(raw_branch_id)) if raw_branch_id else None
        branch_name = str(payload["branch_name"]) if payload.get("branch_name") else None
        branch_code = str(payload["branch_code"]) if payload.get("branch_code") else None
        return CurrentUser(
            user_id=UUID(str(payload["sub"])),
            username=str(payload["username"]),
            role=role,  # type: ignore[arg-type]
            branch_id=branch_id,
            branch_name=branch_name,
            branch_code=branch_code,
        )
    except (jwt.PyJWTError, KeyError, TypeError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        ) from None


def require_librarian(current_user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
    if current_user.role != "Librarian":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Librarian permissions required",
        )
    return current_user


def require_reader(current_user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
    if current_user.role != "Reader":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Reader permissions required",
        )
    return current_user
