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
    due_date: datetime | None = None
    returned_at: datetime | None = None
    is_active: bool
    days_remaining: int | None = None
    is_overdue: bool = False
    status_label: str = "Active"


class LoanListResponse(BaseModel):
    loans: list[LoanReadModel]
