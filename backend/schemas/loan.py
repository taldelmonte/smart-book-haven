from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class LoanReadModel(BaseModel):
    id: UUID
    book_id: UUID
    book_title: str
    user_id: UUID
    username: str
    borrowed_at: datetime
    returned_at: datetime | None = None
    is_active: bool


class LoanListResponse(BaseModel):
    loans: list[LoanReadModel]
