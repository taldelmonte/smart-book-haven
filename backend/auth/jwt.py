from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

import jwt

from backend.config import get_settings


def create_access_token(
    user_id: UUID,
    username: str,
    role: str,
    branch_id: UUID | None = None,
    branch_name: str | None = None,
    branch_code: str | None = None,
) -> str:
    settings = get_settings()
    expire = datetime.now(UTC) + timedelta(minutes=settings.jwt_expire_minutes)
    payload: dict[str, Any] = {
        "sub": str(user_id),
        "username": username,
        "role": role,
        "exp": expire,
    }
    if branch_id is not None:
        payload["branch_id"] = str(branch_id)
    if branch_name:
        payload["branch_name"] = branch_name
    if branch_code:
        payload["branch_code"] = branch_code
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict[str, Any]:
    settings = get_settings()
    return jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
