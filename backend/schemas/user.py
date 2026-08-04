from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

UserRole = Literal["Librarian", "Reader"]


class RegisterUserRequest(BaseModel):
    username: str = Field(min_length=3, max_length=150)
    password: str = Field(min_length=6, max_length=128)
    role: UserRole


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=150)
    password: str = Field(min_length=1, max_length=128)


class RegisterUserResponse(BaseModel):
    status: str
    event_id: int
    aggregate_id: UUID
    event_type: str
    message: str
    access_token: str
    token_type: str = "bearer"
    username: str
    role: UserRole


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: UUID
    username: str
    role: UserRole
    branch_id: UUID | None = None
    branch_name: str | None = None
    branch_code: str | None = None


class UserCredentials(BaseModel):
    id: UUID
    username: str
    password_hash: str
    role: UserRole
    branch_id: UUID | None = None
    branch_name: str | None = None
    branch_code: str | None = None


class UserReadModel(BaseModel):
    id: UUID
    username: str
    role: UserRole
    branch_id: UUID | None = None
    branch_name: str | None = None
    branch_code: str | None = None


class UserListResponse(BaseModel):
    users: list[UserReadModel]
