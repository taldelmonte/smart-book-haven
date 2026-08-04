from uuid import UUID

from pydantic import BaseModel, Field


class BranchReadModel(BaseModel):
    id: UUID
    name: str
    code: str
    address: str | None = None
    is_active: bool = True


class BranchStockInfo(BaseModel):
    branch_id: UUID
    branch_name: str
    branch_code: str
    total_copies: int
    available_copies: int


class BranchListResponse(BaseModel):
    branches: list[BranchReadModel]


class WishlistItemReadModel(BaseModel):
    id: UUID
    book_id: UUID
    title: str
    author: str
    genre: str
    cover_image_url: str | None = None


class WishlistListResponse(BaseModel):
    items: list[WishlistItemReadModel]


class WishlistToggleRequest(BaseModel):
    book_id: UUID


class WishlistToggleResponse(BaseModel):
    book_id: UUID
    wishlisted: bool
    message: str


class RecommendationListResponse(BaseModel):
    books: list[dict[str, object]] = Field(default_factory=list)
