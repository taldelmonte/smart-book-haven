from typing import Any

import requests


class BookLibraryPresenter:
    def __init__(self, view: object) -> None:
        self.view = view
        self.view.set_presenter(self)
        self.base_url = "http://127.0.0.1:8000"
        self.query_url = f"{self.base_url}/api/queries/books"
        self.command_url = f"{self.base_url}/api/commands/books"

    def handle_refresh(self) -> None:
        self._fetch_books({})

    def handle_search(self, title: str, author: str, genre: str) -> None:
        params: dict[str, str] = {}
        if title.strip():
            params["title"] = title.strip()
        if author.strip():
            params["author"] = author.strip()
        if genre.strip():
            params["genre"] = genre.strip()
        self._fetch_books(params)

    def _fetch_books(self, params: dict[str, str]) -> None:
        try:
            response = requests.get(self.query_url, params=params, timeout=10)
        except requests.exceptions.ConnectionError:
            self.view.set_status("Error: Backend unreachable. Run: uvicorn backend.main:app --reload")
            return

        if response.status_code == 200:
            books_data = response.json().get("books", [])
            self.view.display_books(books_data)
            self.view.set_status(f"Loaded {len(books_data)} book(s) from BooksView.")
            return

        detail = self._extract_error_detail(response)
        self.view.set_status(f"Query failed ({response.status_code}): {detail}")

    def handle_add_book(
        self,
        title: str,
        author: str,
        genre: str,
        isbn: str,
        publication_year: int,
        total_copies: int,
    ) -> None:
        if not all([title.strip(), author.strip(), genre.strip(), isbn.strip()]):
            self.view.set_status("All book fields are required before submitting a command.")
            return

        payload: dict[str, Any] = {
            "title": title.strip(),
            "author": author.strip(),
            "genre": genre.strip(),
            "isbn": isbn.strip(),
            "publication_year": publication_year,
            "total_copies": total_copies,
        }

        try:
            response = requests.post(self.command_url, json=payload, timeout=10)
        except requests.exceptions.ConnectionError:
            self.view.set_status("Error: Backend unreachable. Run: uvicorn backend.main:app --reload")
            return

        if response.status_code == 201:
            message = response.json().get("message", "Book created.")
            self.view.set_status(message)
            self.view.clear_add_form()
            self.handle_refresh()
            return

        detail = self._extract_error_detail(response)
        self.view.set_status(f"Command failed ({response.status_code}): {detail}")

    @staticmethod
    def _extract_error_detail(response: requests.Response) -> str:
        try:
            body = response.json()
            if isinstance(body, dict) and "detail" in body:
                detail = body["detail"]
                if isinstance(detail, list):
                    return "; ".join(str(item) for item in detail)
                return str(detail)
        except ValueError:
            pass
        return response.text or "Unknown error"
