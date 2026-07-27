import asyncio
import logging
import re
from typing import Any

import requests

from backend.schemas.book import BookExternalMetadata

logger = logging.getLogger(__name__)

_GOOGLE_BOOKS_URL = "https://www.googleapis.com/books/v1/volumes"
_ISBN_PATTERN = re.compile(r"[^0-9Xx]")


class GoogleBooksGateway:
    """Gateway to the public Google Books API for ISBN metadata enrichment."""

    async def lookup_by_isbn(self, isbn: str) -> BookExternalMetadata | None:
        normalized_isbn = _normalize_isbn(isbn)
        if len(normalized_isbn) not in (10, 13):
            raise ValueError("ISBN must contain 10 or 13 digits")

        payload = await asyncio.to_thread(_fetch_volume_payload, normalized_isbn)
        if payload is None:
            return None
        return _map_volume_to_metadata(normalized_isbn, payload)


def _normalize_isbn(isbn: str) -> str:
    return _ISBN_PATTERN.sub("", isbn.strip())


def _fetch_volume_payload(isbn: str) -> dict[str, Any] | None:
    try:
        response = requests.get(
            _GOOGLE_BOOKS_URL,
            params={"q": f"isbn:{isbn}"},
            timeout=10,
        )
        if response.status_code == 429:
            raise requests.HTTPError("Google Books API rate limit exceeded", response=response)
        response.raise_for_status()
    except requests.RequestException:
        logger.exception("Google Books API request failed for ISBN %s", isbn)
        raise

    body = response.json()
    items = body.get("items")
    if not items:
        return None
    first_item = items[0]
    if not isinstance(first_item, dict):
        return None
    return first_item


def _map_volume_to_metadata(isbn: str, item: dict[str, Any]) -> BookExternalMetadata:
    volume_info = item.get("volumeInfo", {})
    if not isinstance(volume_info, dict):
        volume_info = {}

    authors = volume_info.get("authors")
    author = ", ".join(authors) if isinstance(authors, list) else None

    categories = volume_info.get("categories")
    genre = categories[0] if isinstance(categories, list) and categories else None

    image_links = volume_info.get("imageLinks", {})
    cover_image_url = None
    if isinstance(image_links, dict):
        cover_image_url = image_links.get("thumbnail") or image_links.get("smallThumbnail")

    return BookExternalMetadata(
        isbn=isbn,
        title=volume_info.get("title"),
        author=author,
        description=volume_info.get("description"),
        cover_image_url=cover_image_url,
        genre=genre,
        publication_year=_extract_publication_year(volume_info.get("publishedDate")),
    )


def _extract_publication_year(published_date: object) -> int | None:
    if not isinstance(published_date, str) or not published_date:
        return None
    year_text = published_date.split("-", maxsplit=1)[0]
    if not year_text.isdigit():
        return None
    year = int(year_text)
    if 1000 <= year <= 2100:
        return year
    return None
