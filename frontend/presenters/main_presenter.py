import base64
import mimetypes
from datetime import UTC, datetime, timedelta
from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor
from pathlib import Path
from typing import Any
from urllib.parse import quote

import requests
from PySide6.QtCore import QObject, QTimer, Signal, Slot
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


class _RequestBridge(QObject):
    completed = Signal(str, object)
    failed = Signal(str, str)


class BookLibraryPresenter(QObject):
    def __init__(
        self,
        view: object,
        session: UserSession,
        on_logout: Callable[[], None] | None = None,
    ) -> None:
        super().__init__()
        self.view = view
        self.session = session
        self.on_logout = on_logout
        self.view.set_presenter(self)
        self.base_url = "http://127.0.0.1:8000"
        self.query_url = f"{self.base_url}/api/queries/books"
        self.loans_url = f"{self.base_url}/api/queries/loans"
        self.users_url = f"{self.base_url}/api/queries/users"
        self.dashboard_url = f"{self.base_url}/api/queries/dashboard"
        self.gateway_url = f"{self.base_url}/api/gateway/books/isbn"
        self.cover_upload_url = f"{self.base_url}/api/gateway/images/covers"
        self.command_url = f"{self.base_url}/api/commands/books"
        self._books_cache: list[dict[str, Any]] = []
        self._loans_cache: list[dict[str, Any]] = []
        self._dashboard_cache: dict[str, object] | None = None
        self._wishlist_ids_cache: set[str] = set()
        self._catalog_loaded = False
        self._loans_loaded = False
        self._dashboard_loaded = False
        # Session-scoped authority cache (avoid re-querying role/branch on tab switches).
        self._auth_cache: dict[str, object] = {
            "user_id": session.user_id,
            "username": session.username,
            "role": session.role,
            "branch_id": session.branch_id,
            "branch_name": session.branch_name,
            "branch_code": session.branch_code,
            "can_manage_books": session.role == "Librarian",
            "can_assign_books": session.role == "Librarian",
            "can_wishlist": session.role == "Reader",
        }
        self._catalog_filters: dict[str, str] = {}
        self._catalog_offset = 0
        self._catalog_limit = 24
        self._editing_book_id: str | None = None
        self._dark_theme = True
        self._form_dialog: BookFormDialog | None = None
        self._loans_dialog: BorrowedBooksDialog | None = None
        self._ai_chat_dialog: AiChatView | None = None
        self._ai_chat_presenter: AiChatPresenter | None = None
        self._assign_dialog: object | None = None
        self._request_executor = ThreadPoolExecutor(max_workers=3, thread_name_prefix="library-api")
        self._request_bridge = _RequestBridge()
        self._request_handlers: dict[str, tuple[Callable[[object], None], Callable[[str], None]]] = {}
        self._request_sequence = 0
        self._request_bridge.completed.connect(self._on_request_completed)
        self._request_bridge.failed.connect(self._on_request_failed)
        self.view.set_user_info(
            session.username,
            session.role,
            branch_name=session.branch_name or (
                "Central Branch" if session.role == "Librarian" else None
            ),
            branch_id=session.branch_id,
        )
        self.view.set_theme_button_label(self._dark_theme)

    def start_initial_load(self) -> None:
        self.view.set_status("Loading your library…")
        if self.session.role == "Reader":
            self.view.show_page(1)
        else:
            self.view.show_page(0)
            self.view.set_dashboard_loading(True)
        # Fire catalog + dashboard in parallel without blocking the main window.
        QTimer.singleShot(0, self.handle_refresh)

    def handle_theme_toggle(self) -> None:
        self._dark_theme = not self._dark_theme
        app = QApplication.instance()
        if isinstance(app, QApplication):
            apply_theme(app, self._dark_theme)
        self.view.set_theme_button_label(self._dark_theme)

    def handle_logout(self) -> None:
        self.view.set_status("Signed out.")
        self._request_executor.shutdown(wait=False, cancel_futures=True)
        self.view.close()
        if callable(self.on_logout):
            self.on_logout()

    def handle_refresh(self) -> None:
        self._catalog_filters = {}
        self._catalog_offset = 0
        self._catalog_loaded = False
        self._dashboard_loaded = False
        self._loans_loaded = False
        self._fetch_books(force=True)
        self.handle_refresh_dashboard(force=True)

    def handle_open_borrowed_books(self) -> None:
        self.handle_open_loans_tab()

    def handle_open_dashboard_tab(self) -> None:
        self.handle_refresh_dashboard(force=False)

    def handle_open_catalog_tab(self) -> None:
        if self._catalog_loaded and self._books_cache:
            self.view.display_books(
                self._books_cache,
                total=getattr(self.view, "_catalog_total", len(self._books_cache)),
                offset=self._catalog_offset,
                limit=self._catalog_limit,
                preserve_selection=True,
            )
            if self.session.role == "Reader":
                self.view.set_wishlist_ids(self._wishlist_ids_cache)
            self.view.set_status("Catalog loaded from cache.")
            return
        self._fetch_books(force=True)

    def handle_open_loans_tab(self) -> None:
        self.view.show_page(2)
        self.handle_refresh_loans(force=False)

    def handle_refresh_loans(self, *, force: bool = True) -> None:
        if not force and self._loans_loaded:
            self.view.display_loans(self._loans_cache, self.session.role)
            self.view.set_status(f"Loaded {len(self._loans_cache)} loan(s) from cache.")
            return

        def load_loans() -> list[dict[str, Any]]:
            response = requests.get(
                self.loans_url,
                params={"active_only": False},
                headers=self._auth_headers(),
                timeout=15,
            )
            self._raise_for_unsuccessful_response(response)
            body = response.json()
            loans = body.get("loans", [])
            return loans if isinstance(loans, list) else []

        def display_loans(payload: object) -> None:
            loans = payload if isinstance(payload, list) else []
            self._loans_cache = loans
            self._loans_loaded = True
            self.view.display_loans(loans, self.session.role)
            self.view.set_status(f"Loaded {len(loans)} loan(s).")

        self._run_request("loans", load_loans, display_loans)

    def handle_search(self, title: str, author: str, genre: str) -> None:
        params: dict[str, str] = {}
        if title.strip():
            params["title"] = title.strip()
        if author.strip():
            params["author"] = author.strip()
        if genre.strip():
            params["genre"] = genre.strip()
        self._catalog_filters = params
        self._catalog_offset = 0
        self._fetch_books()

    def handle_catalog_page(self, offset: int) -> None:
        self._catalog_offset = max(0, offset)
        self._fetch_books()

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
        book = None
        if hasattr(self.view, "get_selected_book"):
            book = self.view.get_selected_book()
        if book is None and book_id:
            book = next((item for item in self._books_cache if str(item.get("id")) == book_id), None)
        if not book_id or book is None:
            QMessageBox.information(
                self.view,
                "Edit Book",
                "Select a book card in the catalog first, then click Edit Book.",
            )
            self.view.set_status("Select a book in the catalog to edit.")
            return

        self._editing_book_id = str(book.get("id", book_id))
        self._form_dialog = BookFormDialog(self.view, mode="Edit")
        self._form_dialog.set_presenter(self)
        self._form_dialog.fill_form(book)
        self._form_dialog.set_cover_image(self._fetch_cover_pixmap(book.get("cover_image_url")))
        self._form_dialog.exec()

    def handle_save_book(
        self,
        title: str,
        author: str,
        genre: str,
        isbn: str,
        publication_year: int,
        total_copies: int,
        cover_image_url: str | None = None,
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
            "cover_image_url": cover_image_url,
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
        if not self._auth_cache.get("can_assign_books"):
            QMessageBox.warning(
                self.view,
                "Assign Book",
                "Only library staff can assign books to readers.",
            )
            return
        if not self._auth_cache.get("branch_id"):
            QMessageBox.warning(
                self.view,
                "Assign Book",
                "Your staff account is not linked to a branch. Re-run branch seeding or sign in again.",
            )
            return

        book = next((item for item in self._books_cache if str(item.get("id")) == book_id), None)
        book_title = str(book.get("title", "Unknown book")) if book else "Unknown book"
        headers = self._auth_headers()

        def on_submit(username: str, dialog: object) -> None:
            cleaned = username.strip()
            if not cleaned:
                if hasattr(dialog, "set_busy"):
                    dialog.set_busy(False)
                QMessageBox.warning(self.view, "Assign Book", "Customer username is required.")
                return
            if not self._is_valid_registered_username(cleaned):
                if hasattr(dialog, "set_busy"):
                    dialog.set_busy(False)
                QMessageBox.warning(self.view, "Assign Book", "User not found")
                return

            payload = {"username": cleaned}
            self.view.set_status(f"Assigning '{book_title}' to {cleaned}…")

            def assign_book() -> dict[str, object]:
                response = requests.post(
                    f"{self.command_url}/{book_id}/borrow",
                    json=payload,
                    headers=headers,
                    timeout=15,
                )
                if response.status_code != 201:
                    raise ValueError(self._extract_error_detail(response))
                body = response.json()
                return body if isinstance(body, dict) else {}

            def on_success(payload: object) -> None:
                body = payload if isinstance(payload, dict) else {}
                if hasattr(dialog, "accept"):
                    dialog.accept()
                message = (
                    f"Book assigned successfully! '{book_title}' "
                    f"has been assigned to user '{cleaned}'."
                )
                QMessageBox.information(self.view, "Assign Book", message)
                self.view.set_status(message)
                loan_id = str(body.get("loan_id", ""))
                self._apply_local_assign_success(book_id, book_title, cleaned, loan_id)

            def on_error(message: str) -> None:
                if hasattr(dialog, "set_busy"):
                    dialog.set_busy(False)
                friendly = self._format_assign_error(message)
                QMessageBox.warning(self.view, "Assign Book Failed", friendly)
                self.view.set_status(f"Assign failed: {friendly}")

            self._run_request("assign", assign_book, on_success, on_error=on_error)

        self._assign_dialog = self.view.begin_assign_flow(on_submit)

    def _apply_local_assign_success(
        self,
        book_id: str,
        book_title: str,
        username: str,
        loan_id: str,
    ) -> None:
        """Update catalog card stock and loans table locally — no full catalog reload."""
        self._adjust_local_branch_stock(book_id, delta=-1)
        self.view.display_books(
            self._books_cache,
            total=getattr(self.view, "_catalog_total", len(self._books_cache)),
            offset=self._catalog_offset,
            limit=self._catalog_limit,
            preserve_selection=True,
        )
        borrowed_at = datetime.now(UTC)
        due_date = borrowed_at + timedelta(days=60)
        loan_row: dict[str, Any] = {
            "id": loan_id or f"local-{book_id}-{username}",
            "book_id": book_id,
            "book_title": book_title,
            "user_id": "",
            "username": username,
            "borrowed_at": borrowed_at.isoformat(),
            "due_date": due_date.isoformat(),
            "returned_at": None,
            "is_active": True,
            "days_remaining": 60,
            "is_overdue": False,
            "status_label": "Active",
        }
        self._loans_cache = [loan_row, *self._loans_cache]
        self._loans_loaded = True
        self.view.display_loans(self._loans_cache, self.session.role)
        self._dashboard_loaded = False

    def _adjust_local_branch_stock(self, book_id: str, *, delta: int) -> None:
        branch_id = str(self._auth_cache.get("branch_id") or "")
        branch_name = str(self._auth_cache.get("branch_name") or "")
        for book in self._books_cache:
            if str(book.get("id")) != book_id:
                continue
            branch_stock = book.get("branch_stock")
            if isinstance(branch_stock, list):
                for item in branch_stock:
                    if not isinstance(item, dict):
                        continue
                    matches_id = branch_id and str(item.get("branch_id", "")) == branch_id
                    matches_name = branch_name and str(item.get("branch_name", "")) == branch_name
                    if matches_id or matches_name:
                        available = int(item.get("available_copies", 0) or 0)
                        item["available_copies"] = max(0, available + delta)
                        break
            global_available = int(book.get("available", 0) or 0)
            book["available"] = max(0, global_available + delta)
            break

    def _apply_local_branch_stock_decrement(self, book_id: str) -> None:
        self._adjust_local_branch_stock(book_id, delta=-1)
        self.view.refresh_catalog_cards()

    @staticmethod
    def _format_assign_error(detail: str) -> str:
        normalized = detail.strip().lower()
        mapping = (
            ("user not found", "User not found"),
            ("not found in the system", "User not found"),
            ("user is not a reader", "User is not a Reader"),
            ("only be assigned to reader", "User is not a Reader"),
            ("no available copies in this branch", "No available copies in this branch"),
            ("no available copies at this branch", "No available copies in this branch"),
            (
                "already has an active loan",
                "User already has an active loan for this book",
            ),
            (
                "not linked to a branch",
                "Librarian is not assigned to a branch. Sign in again after branch seeding.",
            ),
        )
        for needle, message in mapping:
            if needle in normalized:
                return message
        return detail.strip() or "Assign failed for an unknown reason."

    def handle_return(self, loan_id: str) -> None:
        if not self._auth_cache.get("can_assign_books"):
            self.view.set_status("Only library staff can process returns at the branch.")
            return

        loan = next((item for item in self._loans_cache if str(item.get("id")) == loan_id), None)
        book_id = str(loan.get("book_id", "")) if loan else ""
        headers = self._auth_headers()
        self.view.set_status("Processing return…")

        def return_book() -> dict[str, object]:
            response = requests.post(
                f"{self.base_url}/api/commands/loans/{loan_id}/return",
                headers=headers,
                timeout=15,
            )
            if response.status_code != 200:
                raise ValueError(self._extract_error_detail(response))
            body = response.json()
            return body if isinstance(body, dict) else {}

        def on_success(payload: object) -> None:
            body = payload if isinstance(payload, dict) else {}
            message = str(body.get("message", "Book returned."))
            self.view.set_status(message)
            self._apply_local_return_success(loan_id, book_id)

        def on_error(message: str) -> None:
            self.view.set_status(f"Return failed: {message}")
            QMessageBox.warning(self.view, "Return Failed", message)

        self._run_request("return", return_book, on_success, on_error=on_error)

    def _apply_local_return_success(self, loan_id: str, book_id: str) -> None:
        now = datetime.now(UTC).isoformat()
        for loan in self._loans_cache:
            if str(loan.get("id")) != loan_id:
                continue
            loan["is_active"] = False
            loan["returned_at"] = now
            loan["status_label"] = "Returned"
            loan["is_overdue"] = False
            loan["days_remaining"] = None
            if not book_id:
                book_id = str(loan.get("book_id", ""))
            break
        self.view.display_loans(self._loans_cache, self.session.role)
        if book_id:
            self._adjust_local_branch_stock(book_id, delta=1)
            self.view.display_books(
                self._books_cache,
                total=getattr(self.view, "_catalog_total", len(self._books_cache)),
                offset=self._catalog_offset,
                limit=self._catalog_limit,
                preserve_selection=True,
            )
        self._dashboard_loaded = False

    def handle_wishlist_toggle(self, book_id: str) -> None:
        if not self._auth_cache.get("can_wishlist"):
            self.view.set_status("Wishlist is available for Readers.")
            return
        headers = self._auth_headers()

        def toggle() -> dict[str, object]:
            response = requests.post(
                f"{self.base_url}/api/queries/wishlist/toggle",
                json={"book_id": book_id},
                headers=headers,
                timeout=15,
            )
            self._raise_for_unsuccessful_response(response)
            body = response.json()
            return body if isinstance(body, dict) else {}

        def on_success(payload: object) -> None:
            body = payload if isinstance(payload, dict) else {}
            wishlisted = bool(body.get("wishlisted"))
            self.view.set_status(str(body.get("message", "Wishlist updated.")))
            if wishlisted:
                self._wishlist_ids_cache.add(book_id)
            else:
                self._wishlist_ids_cache.discard(book_id)
            self.view.set_wishlist_ids(self._wishlist_ids_cache)
            self._dashboard_loaded = False

        self._run_request("wishlist", toggle, on_success)

    def _load_wishlist_ids(self) -> None:
        if self.session.role != "Reader":
            self._wishlist_ids_cache = set()
            self.view.set_wishlist_ids([])
            return
        headers = self._auth_headers()

        def load_ids() -> list[str]:
            response = requests.get(
                f"{self.base_url}/api/queries/wishlist",
                headers=headers,
                timeout=15,
            )
            self._raise_for_unsuccessful_response(response)
            items = response.json().get("items", [])
            return [
                str(item.get("book_id"))
                for item in items
                if isinstance(item, dict) and item.get("book_id")
            ]

        def on_success(payload: object) -> None:
            ids = {str(item) for item in payload} if isinstance(payload, list) else set()
            self._wishlist_ids_cache = ids
            self.view.set_wishlist_ids(ids)

        self._run_request("wishlist-ids", load_ids, on_success)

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
            self._form_dialog.set_cover_image_url(metadata.get("cover_image_url"))
        self.view.set_status(f"Loaded metadata for ISBN {normalized}.")

    def handle_upload_cover(self, file_path: str) -> None:
        if self.session.role != "Librarian":
            self.view.set_status("Only Librarians can upload cover images.")
            return
        path = Path(file_path)
        if not path.exists() or not path.is_file():
            self.view.set_status("Cover image file not found.")
            return
        content_type = mimetypes.guess_type(path.name)[0] or "image/jpeg"
        payload = {
            "filename": path.name,
            "content_base64": base64.b64encode(path.read_bytes()).decode("ascii"),
            "content_type": content_type,
        }
        try:
            response = requests.post(
                self.cover_upload_url,
                json=payload,
                headers=self._auth_headers(),
                timeout=45,
            )
        except requests.exceptions.ConnectionError:
            self.view.set_status("Backend unreachable.")
            return
        if response.status_code != 200:
            self.view.set_status(f"Cover upload failed: {self._extract_error_detail(response)}")
            return
        cover_url = response.json().get("url")
        if self._form_dialog is not None:
            self._form_dialog.set_cover_image_url(cover_url)
            self._form_dialog.set_cover_image(self._fetch_cover_pixmap(cover_url))
        self.view.set_status("Cover uploaded successfully.")

    def handle_book_details(self, book_id: str) -> None:
        book = next((item for item in self._books_cache if str(item.get("id")) == book_id), None)
        if book is None:
            self.view.set_status("Book details not found.")
            return
        self._open_book_details_dialog(book)

    def handle_recommendation_open(self, book: dict[str, Any]) -> None:
        book_id = str(book.get("id", "")).strip()
        if not book_id:
            self.view.set_status("Recommendation book is missing an id.")
            return
        if not any(str(item.get("id")) == book_id for item in self._books_cache):
            self._books_cache.append(book)
        self._open_book_details_dialog(book)

    def _open_book_details_dialog(self, book: dict[str, Any]) -> None:
        description: str | None = None
        cover_pixmap: QPixmap | None = None
        isbn = str(book.get("isbn", "")).strip()
        stored_cover_url = book.get("cover_image_url")
        cover_pixmap = self._fetch_cover_pixmap(stored_cover_url)
        if isbn and cover_pixmap is None:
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
        dialog.populate(
            book,
            description=description,
            cover_pixmap=cover_pixmap,
            branch_id=self.session.branch_id if self.session.role == "Librarian" else None,
            branch_name=self.session.branch_name if self.session.role == "Librarian" else None,
        )
        dialog.exec()

    def handle_open_ai_assistant(self) -> None:
        if self._ai_chat_dialog is None:
            self._ai_chat_dialog = AiChatView(self.view)
            self._ai_chat_presenter = AiChatPresenter(self._ai_chat_dialog, self.session.role)
        self._ai_chat_dialog.show()
        self._ai_chat_dialog.raise_()
        self._ai_chat_dialog.activateWindow()

    def handle_refresh_dashboard(self, *, force: bool = True) -> None:
        if not force and self._dashboard_loaded and self._dashboard_cache is not None:
            self.view.display_dashboard(self._dashboard_cache, self.session.role)
            self.view.set_status("Dashboard loaded from cache.")
            return

        self.view.set_dashboard_loading(True)
        self._bootstrap_dashboard_from_catalog_cache()

        endpoint = "librarian" if self.session.role == "Librarian" else "reader"
        headers = self._auth_headers()

        def load_dashboard() -> dict[str, object]:
            response = requests.get(
                f"{self.dashboard_url}/{endpoint}",
                headers=headers,
                timeout=15,
            )
            self._raise_for_unsuccessful_response(response)
            body = response.json()
            return body if isinstance(body, dict) else {}

        def display_dashboard(payload: object) -> None:
            data = payload if isinstance(payload, dict) else {}
            self._dashboard_cache = data
            self._dashboard_loaded = True
            self.view.display_dashboard(data, self.session.role)
            self.view.set_status("Dashboard updated.")

        def on_error(message: str) -> None:
            self.view.set_dashboard_loading(False)
            self.view.set_status(f"Dashboard failed: {message}")

        self._run_request("dashboard", load_dashboard, display_dashboard, on_error=on_error)

    def _bootstrap_dashboard_from_catalog_cache(self) -> None:
        """Show Total Books / Available Copies immediately from local catalog cache."""
        if self.session.role != "Librarian" or not self._catalog_loaded:
            return
        total_books = int(getattr(self.view, "_catalog_total", len(self._books_cache)) or 0)
        available = 0
        branch_id = str(self._auth_cache.get("branch_id") or "")
        branch_name = str(self._auth_cache.get("branch_name") or "")
        for book in self._books_cache:
            branch_stock = book.get("branch_stock")
            matched = False
            if isinstance(branch_stock, list):
                for item in branch_stock:
                    if not isinstance(item, dict):
                        continue
                    matches_id = branch_id and str(item.get("branch_id", "")) == branch_id
                    matches_name = branch_name and str(item.get("branch_name", "")) == branch_name
                    if matches_id or matches_name:
                        available += int(item.get("available_copies", 0) or 0)
                        matched = True
                        break
            if not matched:
                available += int(book.get("available", 0) or 0)
        self.view.apply_dashboard_bootstrap(
            {
                "total_books": total_books,
                "available_copies": available,
                "active_loans": "…",
                "registered_users": "…",
            },
            self.session.role,
        )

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

    def _fetch_books(self, *, force: bool = True) -> None:
        if not force and self._catalog_loaded and self._books_cache:
            self.view.display_books(
                self._books_cache,
                total=getattr(self.view, "_catalog_total", len(self._books_cache)),
                offset=self._catalog_offset,
                limit=self._catalog_limit,
                preserve_selection=True,
            )
            return

        params = {
            **self._catalog_filters,
            "offset": str(self._catalog_offset),
            "limit": str(self._catalog_limit),
        }

        def load_books() -> dict[str, object]:
            response = requests.get(self.query_url, params=params, timeout=20)
            self._raise_for_unsuccessful_response(response)
            body = response.json()
            return body if isinstance(body, dict) else {}

        def display_books(payload: object) -> None:
            body = payload if isinstance(payload, dict) else {}
            books_value = body.get("books", [])
            books = books_value if isinstance(books_value, list) else []
            total = int(body.get("total", len(books)) or 0)
            offset = int(body.get("offset", self._catalog_offset) or 0)
            limit = int(body.get("limit", self._catalog_limit) or self._catalog_limit)
            self._books_cache = books
            self._catalog_loaded = True
            self.view.set_catalog_borrow_enabled(bool(self._auth_cache.get("can_assign_books")))
            self.view.display_books(books, total=total, offset=offset, limit=limit)
            self.view.set_status(f"Loaded {len(books)} of {total} book(s).")
            if self.session.role == "Reader":
                self._load_wishlist_ids()
            # Once catalog is warm, seed dashboard cards immediately if still loading.
            if self.session.role == "Librarian" and not self._dashboard_loaded:
                self._bootstrap_dashboard_from_catalog_cache()

        self._run_request("books", load_books, display_books)

    def _run_request(
        self,
        name: str,
        operation: Callable[[], object],
        on_success: Callable[[object], None],
        on_error: Callable[[str], None] | None = None,
    ) -> None:
        self._request_sequence += 1
        request_id = f"{name}:{self._request_sequence}"
        error_handler = on_error or (
            lambda message: self.view.set_status(f"{name.title()} failed: {message}")
        )
        self._request_handlers[request_id] = (on_success, error_handler)
        future = self._request_executor.submit(operation)
        future.add_done_callback(
            lambda task, request_name=request_id: self._deliver_request_result(request_name, task)
        )

    def _deliver_request_result(self, name: str, future: Future[object]) -> None:
        try:
            self._request_bridge.completed.emit(name, future.result())
        except (requests.RequestException, ValueError) as exc:
            self._request_bridge.failed.emit(name, str(exc) or "Network request failed.")
        except Exception as exc:
            self._request_bridge.failed.emit(name, f"Unexpected error: {exc}")

    @Slot(str, object)
    def _on_request_completed(self, name: str, payload: object) -> None:
        handlers = self._request_handlers.pop(name, None)
        if handlers is not None:
            handlers[0](payload)

    @Slot(str, str)
    def _on_request_failed(self, name: str, message: str) -> None:
        handlers = self._request_handlers.pop(name, None)
        if handlers is not None:
            handlers[1](message)

    @staticmethod
    def _raise_for_unsuccessful_response(response: requests.Response) -> None:
        if response.status_code >= 400:
            raise requests.HTTPError(
                BookLibraryPresenter._extract_error_detail(response),
                response=response,
            )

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
