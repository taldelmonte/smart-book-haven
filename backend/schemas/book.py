from uuid import UUID

from pydantic import BaseModel, Field

from backend.schemas.branch import BranchStockInfo


class CreateBookRequest(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    author: str = Field(min_length=1, max_length=255)
    genre: str = Field(min_length=1, max_length=100)
    isbn: str = Field(min_length=1, max_length=20)
    publication_year: int = Field(ge=1000, le=2100)
    total_copies: int = Field(ge=1)
    cover_image_url: str | None = Field(default=None, max_length=1000)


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
    cover_image_url: str | None = None
    branch_stock: list[BranchStockInfo] = Field(default_factory=list)
    wishlisted: bool = False


class BookSearchFilters(BaseModel):
    title: str | None = None
    author: str | None = None
    genre: str | None = None


class BookListResponse(BaseModel):
    books: list[BookReadModel]
    total: int
    offset: int = Field(ge=0)
    limit: int = Field(ge=1)


class ChartSlice(BaseModel):
    label: str
    value: int


class BookStatisticsResponse(BaseModel):
    genre_distribution: list[ChartSlice]
    availability_distribution: list[ChartSlice]


class BookExternalMetadata(BaseModel):
    isbn: str
    title: str | None = None
    author: str | None = None
    description: str | None = None
    cover_image_url: str | None = None
    genre: str | None = None
    publication_year: int | None = None


class UpdateBookRequest(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    author: str = Field(min_length=1, max_length=255)
    genre: str = Field(min_length=1, max_length=100)
    isbn: str = Field(min_length=1, max_length=20)
    publication_year: int = Field(ge=1000, le=2100)
    total_copies: int = Field(ge=1)
    cover_image_url: str | None = Field(default=None, max_length=1000)


class BorrowBookRequest(BaseModel):
    username: str = Field(min_length=1, max_length=150)
    user_id: UUID | None = None


class CommandResponse(BaseModel):
    status: str
    event_id: int
    aggregate_id: UUID
    event_type: str
    message: str
    loan_id: UUID | None = None
