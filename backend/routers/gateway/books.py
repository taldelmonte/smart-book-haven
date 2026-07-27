import logging

import requests
from fastapi import APIRouter, HTTPException, status

from backend.gateways.google_books import GoogleBooksGateway
from backend.schemas.book import BookExternalMetadata

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/gateway/books", tags=["Gateway"])
_gateway = GoogleBooksGateway()


@router.get("/isbn/{isbn}", response_model=BookExternalMetadata)
async def lookup_book_by_isbn(isbn: str) -> BookExternalMetadata:
    """Gateway pathway: enrich book metadata from Google Books by ISBN."""
    try:
        metadata = await _gateway.lookup_by_isbn(isbn)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))
    except requests.HTTPError as exc:
        if exc.response is not None and exc.response.status_code == 429:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Google Books API rate limit exceeded. Please retry shortly.",
            ) from exc
        logger.exception("External gateway error during ISBN lookup")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="External book metadata service unavailable",
        ) from exc
    except requests.RequestException:
        logger.exception("External gateway error during ISBN lookup")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="External book metadata service unavailable",
        )

    if metadata is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Book not found for ISBN")

    return metadata
