from dataclasses import dataclass


@dataclass(frozen=True)
class UserSession:
    access_token: str
    user_id: str
    username: str
    role: str
