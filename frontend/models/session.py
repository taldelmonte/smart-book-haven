from dataclasses import dataclass


@dataclass(frozen=True)
class UserSession:
    access_token: str
    user_id: str
    username: str
    role: str
    branch_id: str | None = None
    branch_name: str | None = None
    branch_code: str | None = None
