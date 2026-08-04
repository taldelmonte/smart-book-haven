from pydantic import BaseModel

from backend.schemas.book import ChartSlice


class ReaderDashboardResponse(BaseModel):
    active_loans: int
    returned_loans: int
    books_read_this_year: int = 0
    reading_goal: int = 12
    reading_goal_progress: float = 0.0
    days_until_nearest_due: int | None = None
    favorite_genre: str | None = None
    genre_distribution: list[ChartSlice]
    loan_status_distribution: list[ChartSlice]
    recommendations: list[dict] = []


class LibrarianDashboardResponse(BaseModel):
    total_books: int
    total_copies: int
    available_copies: int
    active_loans: int
    registered_users: int
    genre_distribution: list[ChartSlice]
    availability_distribution: list[ChartSlice]
