import argparse
import base64
import getpass
import mimetypes
import time
from dataclasses import dataclass
from typing import Any

import requests


DEFAULT_BASE_URL = "http://127.0.0.1:8000"
OPEN_LIBRARY_COVER_URL = "https://covers.openlibrary.org/b/isbn/{isbn}-L.jpg?default=false"
TRANSIENT_STATUS_CODES = {429, 500, 502, 503, 504}


@dataclass(frozen=True)
class PopulateOptions:
    base_url: str
    username: str
    password: str
    limit: int | None
    overwrite: bool
    dry_run: bool
    default_publication_year: int
    delay_seconds: float
    retries: int
    source: str


def parse_args() -> PopulateOptions:
    parser = argparse.ArgumentParser(
        description="Populate missing book cover images through OpenLibrary, Google Books, and Cloudinary."
    )
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL)
    parser.add_argument("--username", required=True, help="Librarian username")
    parser.add_argument("--password", help="Librarian password. Prompts when omitted.")
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--overwrite", action="store_true", help="Replace existing cover URLs")
    parser.add_argument("--dry-run", action="store_true", help="Show planned updates only")
    parser.add_argument("--default-publication-year", type=int, default=2020)
    parser.add_argument("--delay", type=float, default=1.0, help="Seconds to wait between books")
    parser.add_argument("--retries", type=int, default=2, help="Retries for transient gateway failures")
    parser.add_argument(
        "--source",
        choices=("auto", "openlibrary", "google"),
        default="auto",
        help="Cover source. auto tries OpenLibrary first, then Google Books.",
    )
    args = parser.parse_args()
    password = args.password or getpass.getpass("Password: ")
    return PopulateOptions(
        base_url=str(args.base_url).rstrip("/"),
        username=str(args.username),
        password=password,
        limit=args.limit,
        overwrite=bool(args.overwrite),
        dry_run=bool(args.dry_run),
        default_publication_year=int(args.default_publication_year),
        delay_seconds=max(0.0, float(args.delay)),
        retries=max(0, int(args.retries)),
        source=str(args.source),
    )


def main() -> None:
    options = parse_args()
    session = requests.Session()
    token, role = login(session, options)
    if role != "Librarian":
        raise SystemExit("Only Librarian accounts can populate cover images.")
    session.headers.update({"Authorization": f"Bearer {token}"})

    books = list_books(session, options.base_url)
    candidates = [
        book
        for book in books
        if options.overwrite or not str(book.get("cover_image_url") or "").strip()
    ]
    if options.limit is not None:
        candidates = candidates[: options.limit]

    print(f"Found {len(books)} books; {len(candidates)} cover update candidate(s).")
    updated = 0
    skipped = 0
    failed = 0
    for index, book in enumerate(candidates, start=1):
        try:
            result = populate_cover_for_book(session, options, book)
        except (requests.RequestException, ValueError) as exc:
            failed += 1
            print(f"FAILED {book.get('title', 'Unknown')}: {exc}")
        else:
            if result == "updated":
                updated += 1
            else:
                skipped += 1
        if index < len(candidates) and options.delay_seconds > 0:
            time.sleep(options.delay_seconds)

    print(f"Done. Updated: {updated}; skipped: {skipped}; failed: {failed}.")


def login(session: requests.Session, options: PopulateOptions) -> tuple[str, str]:
    response = session.post(
        f"{options.base_url}/api/auth/login",
        json={"username": options.username, "password": options.password},
        timeout=15,
    )
    response.raise_for_status()
    body = response.json()
    return str(body["access_token"]), str(body["role"])


def list_books(session: requests.Session, base_url: str) -> list[dict[str, Any]]:
    books: list[dict[str, Any]] = []
    offset = 0
    limit = 100
    while True:
        response = session.get(
            f"{base_url}/api/queries/books",
            params={"offset": offset, "limit": limit},
            timeout=30,
        )
        response.raise_for_status()
        body = response.json()
        page = body.get("books", [])
        if not isinstance(page, list):
            return books
        books.extend(item for item in page if isinstance(item, dict))
        total = int(body.get("total", len(books)) or 0)
        offset += len(page)
        if not page or offset >= total:
            return books


def populate_cover_for_book(
    session: requests.Session,
    options: PopulateOptions,
    book: dict[str, Any],
) -> str:
    isbn = str(book.get("isbn", "")).strip()
    title = str(book.get("title", "Unknown")).strip() or "Unknown"
    if not isbn:
        print(f"SKIP {title}: missing ISBN")
        return "skipped"

    image_payload, source_name, publication_year = resolve_cover_payload(session, options, isbn)
    if image_payload is None:
        print(f"SKIP {title}: no cover found from {options.source}")
        return "skipped"

    if not isinstance(publication_year, int):
        publication_year = options.default_publication_year

    if options.dry_run:
        print(f"DRY RUN {title}: would upload {source_name} cover")
        return "skipped"

    cloudinary_url = upload_cover(session, options, image_payload)
    update_book(session, options, book, cloudinary_url, publication_year)
    print(f"UPDATED {title}: {cloudinary_url} ({source_name})")
    return "updated"


def resolve_cover_payload(
    session: requests.Session,
    options: PopulateOptions,
    isbn: str,
) -> tuple[dict[str, str] | None, str, int | None]:
    if options.source in {"auto", "openlibrary"}:
        image_payload = download_openlibrary_cover_payload(isbn)
        if image_payload is not None:
            return image_payload, "OpenLibrary", None
        if options.source == "openlibrary":
            return None, "OpenLibrary", None

    metadata = lookup_metadata(session, options, isbn)
    cover_url = str(metadata.get("cover_image_url") or "").strip()
    if not cover_url:
        return None, "Google Books", None
    publication_year = metadata.get("publication_year")
    image_payload = download_cover_payload(cover_url, isbn, "google-books")
    return image_payload, "Google Books", publication_year if isinstance(publication_year, int) else None


def lookup_metadata(
    session: requests.Session,
    options: PopulateOptions,
    isbn: str,
) -> dict[str, Any]:
    response = request_with_retries(
        session,
        "GET",
        f"{options.base_url}/api/gateway/books/isbn/{isbn}",
        retries=options.retries,
        timeout=20,
    )
    if response.status_code == 404:
        return {}
    response.raise_for_status()
    body = response.json()
    return body if isinstance(body, dict) else {}


def download_openlibrary_cover_payload(isbn: str) -> dict[str, str] | None:
    cover_url = OPEN_LIBRARY_COVER_URL.format(isbn=isbn)
    try:
        return download_cover_payload(cover_url, isbn, "openlibrary")
    except requests.HTTPError as exc:
        if exc.response is not None and exc.response.status_code == 404:
            return None
        raise


def download_cover_payload(cover_url: str, isbn: str, source_slug: str) -> dict[str, str]:
    normalized_url = cover_url.replace("http://", "https://", 1)
    response = requests.get(normalized_url, timeout=30)
    response.raise_for_status()
    content_type = response.headers.get("content-type", "image/jpeg").split(";", maxsplit=1)[0]
    if not content_type.startswith("image/"):
        raise ValueError(f"Unexpected cover content type: {content_type}")
    extension = mimetypes.guess_extension(content_type) or ".jpg"
    return {
        "filename": f"{isbn}-{source_slug}-cover{extension}",
        "content_base64": base64.b64encode(response.content).decode("ascii"),
        "content_type": content_type,
    }


def request_with_retries(
    session: requests.Session,
    method: str,
    url: str,
    retries: int,
    **kwargs: Any,
) -> requests.Response:
    last_response: requests.Response | None = None
    for attempt in range(retries + 1):
        response = session.request(method, url, **kwargs)
        if response.status_code not in TRANSIENT_STATUS_CODES:
            return response
        last_response = response
        if attempt < retries:
            wait_seconds = 2**attempt
            print(
                f"Transient {response.status_code} from {url}; "
                f"retrying in {wait_seconds}s..."
            )
            time.sleep(wait_seconds)
    if last_response is not None:
        return last_response
    raise RuntimeError("Request retry loop did not produce a response.")


def upload_cover(
    session: requests.Session,
    options: PopulateOptions,
    image_payload: dict[str, str],
) -> str:
    response = request_with_retries(
        session,
        "POST",
        f"{options.base_url}/api/gateway/images/covers",
        retries=options.retries,
        json=image_payload,
        timeout=45,
    )
    response.raise_for_status()
    url = response.json().get("url")
    if not isinstance(url, str) or not url:
        raise ValueError("Cover upload response did not include a URL.")
    return url


def update_book(
    session: requests.Session,
    options: PopulateOptions,
    book: dict[str, Any],
    cover_image_url: str,
    publication_year: int,
) -> None:
    book_id = str(book["id"])
    payload = {
        "title": str(book.get("title", "")).strip(),
        "author": str(book.get("author", "")).strip(),
        "genre": str(book.get("genre", "")).strip(),
        "isbn": str(book.get("isbn", "")).strip(),
        "publication_year": publication_year,
        "total_copies": int(book.get("total_copies", 1) or 1),
        "cover_image_url": cover_image_url,
    }
    response = request_with_retries(
        session,
        "PUT",
        f"{options.base_url}/api/commands/books/{book_id}",
        retries=options.retries,
        json=payload,
        timeout=30,
    )
    response.raise_for_status()


if __name__ == "__main__":
    main()
