from pydantic import BaseModel

from backend.schemas.book import ChartSlice


class ReaderDashboardResponse(BaseModel):
    active_loans: int
    returned_loans: int
    favorite_genre: str | None = None
    genre_distribution: list[ChartSlice]
    loan_status_distribution: list[ChartSlice]


class LibrarianDashboardResponse(BaseModel):
    total_books: int
    total_copies: int
    available_copies: int
    active_loans: int
    registered_users: int
    genre_distribution: list[ChartSlice]
    availability_distribution: list[ChartSlice]
