from uuid import UUID

from pydantic import BaseModel, Field


class CreateBookRequest(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    author: str = Field(min_length=1, max_length=255)
    genre: str = Field(min_length=1, max_length=100)
    isbn: str = Field(min_length=1, max_length=20)
    publication_year: int = Field(ge=1000, le=2100)
    total_copies: int = Field(ge=1)


class CreateBookResponse(BaseModel):
    status: str
    event_id: int
    aggregate_id: UUID
    event_type: str
    message: str


class BookReadModel(BaseModel):
    id: UUID
    title: str
    author: str
    genre: str
    isbn: str
    total_copies: int
    available: int


class BookSearchFilters(BaseModel):
    title: str | None = None
    author: str | None = None
    genre: str | None = None


class BookListResponse(BaseModel):
    books: list[BookReadModel]
