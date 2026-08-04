import logging

import pyodbc
from fastapi import APIRouter, Depends, HTTPException, status

from backend.auth.dependencies import CurrentUser, get_current_user, require_reader
from backend.db.schema import ensure_branches_schema_exists
from backend.handlers.branch_queries import BranchQueryHandler
from backend.handlers.wishlist_queries import WishlistQueryHandler
from backend.schemas.branch import (
    BranchListResponse,
    RecommendationListResponse,
    WishlistListResponse,
    WishlistToggleRequest,
    WishlistToggleResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/queries", tags=["Queries"])
_branch_handler = BranchQueryHandler()
_wishlist_handler = WishlistQueryHandler()


@router.get("/branches", response_model=BranchListResponse)
async def list_branches() -> BranchListResponse:
    try:
        ensure_branches_schema_exists()
        branches = await _branch_handler.list_branches()
    except pyodbc.Error:
        logger.exception("Database error during branch query")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database operation failed",
        )
    return BranchListResponse(branches=branches)


@router.get("/wishlist", response_model=WishlistListResponse)
async def list_wishlist(
    current_user: CurrentUser = Depends(require_reader),
) -> WishlistListResponse:
    try:
        ensure_branches_schema_exists()
        items = await _wishlist_handler.list_wishlist(current_user.user_id)
    except pyodbc.Error:
        logger.exception("Database error during wishlist query")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database operation failed",
        )
    return WishlistListResponse(items=items)


@router.post("/wishlist/toggle", response_model=WishlistToggleResponse)
async def toggle_wishlist(
    request: WishlistToggleRequest,
    current_user: CurrentUser = Depends(require_reader),
) -> WishlistToggleResponse:
    try:
        ensure_branches_schema_exists()
        wishlisted = await _wishlist_handler.toggle_wishlist(
            current_user.user_id,
            request.book_id,
        )
    except pyodbc.Error:
        logger.exception("Database error during wishlist toggle")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database operation failed",
        )
    return WishlistToggleResponse(
        book_id=request.book_id,
        wishlisted=wishlisted,
        message="Added to wishlist" if wishlisted else "Removed from wishlist",
    )


@router.get("/recommendations", response_model=RecommendationListResponse)
async def list_recommendations(
    current_user: CurrentUser = Depends(get_current_user),
) -> RecommendationListResponse:
    try:
        books = await _wishlist_handler.recommendations(current_user.user_id, limit=5)
    except pyodbc.Error:
        logger.exception("Database error during recommendations query")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database operation failed",
        )
    return RecommendationListResponse(books=[book.model_dump(mode="json") for book in books])
