from typing import Any
from urllib.parse import quote

import requests
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QApplication, QMessageBox

from models.session import UserSession
from presenters.ai_chat_presenter import AiChatPresenter
from ui.theme import apply_theme
from views.ai_chat_view import AiChatView
from views.book_details_dialog import BookDetailsDialog
from views.book_form_dialog import BookFormDialog
from views.borrowed_books_dialog import BorrowedBooksDialog


_BLOCKED_USERNAMES = {"library", "admin", "system", "guest", "anonymous"}


class BookLibraryPresenter:
    def __init__(self, view: object, session: UserSession) -> None:
        self.view = view
        self.session = session
        self.view.set_presenter(self)
        self.base_url = "http://127.0.0.1:8000"
        self.query_url = f"{self.base_url}/api/queries/books"
        self.loans_url = f"{self.base_url}/api/queries/loans"
        self.users_url = f"{self.base_url}/api/queries/users"
        self.gateway_url = f"{self.base_url}/api/gateway/books/isbn"
        self.command_url = f"{self.base_url}/api/commands/books"
        self._books_cache: list[dict[str, Any]] = []
        self._editing_book_id: str | None = None
        self._dark_theme = True
        self._form_dialog: BookFormDialog | None = None
        self._loans_dialog: BorrowedBooksDialog | None = None
        self._ai_chat_dialog: AiChatView | None = None
        self._ai_chat_presenter: AiChatPresenter | None = None
        self.view.set_user_info(session.username, session.role)
        self.view.set_theme_button_label(self._dark_theme)
        self.handle_refresh()

    def handle_theme_toggle(self) -> None:
        self._dark_theme = not self._dark_theme
        app = QApplication.instance()
        if isinstance(app, QApplication):
            apply_theme(app, self._dark_theme)
        self.view.set_theme_button_label(self._dark_theme)

    def handle_refresh(self) -> None:
        self._fetch_books({})

    def handle_open_borrowed_books(self) -> None:
        if self._loans_dialog is None:
            self._loans_dialog = BorrowedBooksDialog(self.view)
            self._loans_dialog.set_presenter(self)
        self.handle_refresh_loans()
        self._loans_dialog.exec()
        # Closing the loans dialog should refresh catalog availability.
        self._fetch_books({})

    def handle_refresh_loans(self) -> None:
        try:
            response = requests.get(self.loans_url, params={"active_only": True}, timeout=15)
        except requests.exceptions.ConnectionError:
            self.view.set_status("Backend unreachable.")
            return
        if response.status_code != 200:
            self.view.set_status(self._extract_error_detail(response))
            return
        loans = response.json().get("loans", [])
        if self._loans_dialog is not None:
            self._loans_dialog.display_loans(loans)
        self.view.set_status(f"Loaded {len(loans)} active loan(s).")

    def handle_search(self, title: str, author: str, genre: str) -> None:
        params: dict[str, str] = {}
        if title.strip():
            params["title"] = title.strip()
        if author.strip():
            params["author"] = author.strip()
        if genre.strip():
            params["genre"] = genre.strip()
        self._fetch_books(params)

    def handle_open_create_dialog(self) -> None:
        if self.session.role != "Librarian":
            self.view.set_status("Only Librarians can add books.")
            return
        self._editing_book_id = None
        self._form_dialog = BookFormDialog(self.view, mode="Create")
        self._form_dialog.set_presenter(self)
        self._form_dialog.exec()

    def handle_open_edit_dialog(self) -> None:
        if self.session.role != "Librarian":
            self.view.set_status("Only Librarians can edit books.")
            return
        book_id = self.view.get_selected_book_id()
        if not book_id:
            self.view.set_status("Select a book in the catalog to edit.")
            return
        book = next((item for item in self._books_cache if str(item.get("id")) == book_id), None)
        if book is None:
            self.view.set_status("Selected book not found. Refresh and try again.")
            return
        self._editing_book_id = book_id
        self._form_dialog = BookFormDialog(self.view, mode="Edit")
        self._form_dialog.set_presenter(self)
        self._form_dialog.fill_form(book)
        self._form_dialog.exec()

    def handle_save_book(
        self,
        title: str,
        author: str,
        genre: str,
        isbn: str,
        publication_year: int,
        total_copies: int,
    ) -> None:
        if self.session.role != "Librarian":
            self.view.set_status("Only Librarians can manage books.")
            return
        if not all([title.strip(), author.strip(), genre.strip(), isbn.strip()]):
            self.view.set_status("All book fields are required.")
            return

        payload: dict[str, Any] = {
            "title": title.strip(),
            "author": author.strip(),
            "genre": genre.strip(),
            "isbn": isbn.strip(),
            "publication_year": publication_year,
            "total_copies": total_copies,
        }

        if self._editing_book_id:
            url = f"{self.command_url}/{self._editing_book_id}"
            method = requests.put
        else:
            url = self.command_url
            method = requests.post

        try:
            response = method(url, json=payload, headers=self._auth_headers(), timeout=15)
        except requests.exceptions.ConnectionError:
            self.view.set_status("Backend unreachable.")
            return

        if response.status_code in (200, 201):
            message = response.json().get("message", "Book saved.")
            self.view.set_status(message)
            if self._form_dialog is not None:
                self._form_dialog.accept()
                self._form_dialog = None
            self._editing_book_id = None
            self.handle_refresh()
            return
        self.view.set_status(
            f"Save failed ({response.status_code}): {self._extract_error_detail(response)}"
        )

    def handle_delete_book(self) -> None:
        if self.session.role != "Librarian":
            self.view.set_status("Only Librarians can delete books.")
            return
        book_id = self.view.get_selected_book_id()
        if not book_id:
            self.view.set_status("Select a book to delete.")
            return
        confirm = QMessageBox.question(
            self.view,
            "Delete Book",
            "Are you sure you want to delete the selected book?",
        )
        if confirm != QMessageBox.StandardButton.Yes:
            return

        try:
            response = requests.delete(
                f"{self.command_url}/{book_id}",
                headers=self._auth_headers(),
                timeout=15,
            )
        except requests.exceptions.ConnectionError:
            self.view.set_status("Backend unreachable.")
            return

        if response.status_code == 200:
            self.view.set_status(response.json().get("message", "Book deleted."))
            self.handle_refresh()
            return
        self.view.set_status(
            f"Delete failed ({response.status_code}): {self._extract_error_detail(response)}"
        )

    def handle_borrow(self, book_id: str) -> None:
        user_payload = self._resolve_borrow_user()
        if user_payload is None:
            return

        payload = {
            "user_id": user_payload["id"],
            "username": user_payload["username"],
        }
        try:
            response = requests.post(
                f"{self.command_url}/{book_id}/borrow",
                json=payload,
                headers=self._auth_headers(),
                timeout=15,
            )
        except requests.exceptions.ConnectionError:
            self.view.set_status("Backend unreachable.")
            return

        if response.status_code == 201:
            self.view.set_status(response.json().get("message", "Book borrowed."))
            self._fetch_books({})
            if self._loans_dialog is not None and self._loans_dialog.isVisible():
                self.handle_refresh_loans()
            return
        self.view.set_status(
            f"Borrow failed ({response.status_code}): {self._extract_error_detail(response)}"
        )

    def handle_return(self, loan_id: str) -> None:
        try:
            response = requests.post(
                f"{self.base_url}/api/commands/loans/{loan_id}/return",
                headers=self._auth_headers(),
                timeout=15,
            )
        except requests.exceptions.ConnectionError:
            self.view.set_status("Backend unreachable.")
            return

        if response.status_code == 200:
            self.view.set_status(response.json().get("message", "Book returned."))
            self.handle_refresh_loans()
            self._fetch_books({})
            return
        self.view.set_status(
            f"Return failed ({response.status_code}): {self._extract_error_detail(response)}"
        )

    def handle_isbn_lookup(self, isbn: str) -> None:
        if self.session.role != "Librarian":
            self.view.set_status("Only Librarians can lookup ISBN metadata.")
            return
        normalized = isbn.strip()
        if not normalized:
            return
        try:
            response = requests.get(
                f"{self.gateway_url}/{quote(normalized, safe='')}",
                timeout=15,
            )
        except requests.exceptions.ConnectionError:
            self.view.set_status("Backend unreachable.")
            return
        if response.status_code != 200:
            self.view.set_status(f"ISBN lookup failed: {self._extract_error_detail(response)}")
            return
        metadata = response.json()
        if self._form_dialog is not None:
            self._form_dialog.fill_book_metadata(metadata)
            pixmap = self._fetch_cover_pixmap(metadata.get("cover_image_url"))
            self._form_dialog.set_cover_image(pixmap)
        self.view.set_status(f"Loaded metadata for ISBN {normalized}.")

    def handle_book_details(self, book_id: str) -> None:
        book = next((item for item in self._books_cache if str(item.get("id")) == book_id), None)
        if book is None:
            self.view.set_status("Book details not found.")
            return

        description: str | None = None
        cover_pixmap: QPixmap | None = None
        isbn = str(book.get("isbn", "")).strip()
        if isbn:
            try:
                response = requests.get(
                    f"{self.gateway_url}/{quote(isbn, safe='')}",
                    timeout=15,
                )
                if response.status_code == 200:
                    metadata = response.json()
                    if isinstance(metadata.get("description"), str):
                        description = metadata["description"]
                    cover_pixmap = self._fetch_cover_pixmap(metadata.get("cover_image_url"))
            except requests.exceptions.RequestException:
                pass

        dialog = BookDetailsDialog(self.view)
        dialog.populate(book, description=description, cover_pixmap=cover_pixmap)
        dialog.exec()

    def handle_open_ai_assistant(self) -> None:
        if self._ai_chat_dialog is None:
            self._ai_chat_dialog = AiChatView(self.view)
            self._ai_chat_presenter = AiChatPresenter(self._ai_chat_dialog, self.session.role)
        self._ai_chat_dialog.show()
        self._ai_chat_dialog.raise_()
        self._ai_chat_dialog.activateWindow()

    def _resolve_borrow_user(self) -> dict[str, str] | None:
        if self.session.role == "Reader":
            if not self._is_valid_registered_username(self.session.username):
                self.view.set_status("Only registered user accounts can borrow books.")
                return None
            return {"id": self.session.user_id, "username": self.session.username}

        try:
            response = requests.get(self.users_url, timeout=15)
        except requests.exceptions.ConnectionError:
            self.view.set_status("Backend unreachable.")
            return None
        if response.status_code != 200:
            self.view.set_status("Failed to load users for assignment.")
            return None

        users = [
            {
                "id": str(user["id"]),
                "username": str(user["username"]),
                "role": str(user["role"]),
            }
            for user in response.json().get("users", [])
            if self._is_valid_registered_username(str(user.get("username", "")))
            and str(user.get("role", "")) in {"Reader", "Librarian"}
        ]
        if not users:
            self.view.set_status("No registered user accounts available for assignment.")
            return None
        return self.view.pick_user_for_assignment(users)

    @staticmethod
    def _is_valid_registered_username(username: str) -> bool:
        cleaned = username.strip().lower()
        if not cleaned:
            return False
        if cleaned in _BLOCKED_USERNAMES:
            return False
        if "library" in cleaned:
            return False
        return True

    def _fetch_books(self, params: dict[str, str]) -> None:
        try:
            response = requests.get(self.query_url, params=params, timeout=20)
        except requests.exceptions.ConnectionError:
            self.view.set_status("Backend unreachable.")
            return
        if response.status_code != 200:
            self.view.set_status(f"Query failed: {self._extract_error_detail(response)}")
            return
        books_data = response.json().get("books", [])
        self._books_cache = books_data
        self.view.display_books(books_data)
        self.view.set_status(f"Loaded {len(books_data)} book(s).")

    def _fetch_cover_pixmap(self, cover_image_url: object) -> QPixmap | None:
        if not isinstance(cover_image_url, str) or not cover_image_url.strip():
            return None
        try:
            response = requests.get(cover_image_url, timeout=10)
        except requests.exceptions.RequestException:
            return None
        if response.status_code != 200:
            return None
        pixmap = QPixmap()
        if pixmap.loadFromData(response.content):
            return pixmap
        return None

    def _auth_headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.session.access_token}"}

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
