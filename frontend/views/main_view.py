from PySide6.QtCore import Qt, Slot
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QStatusBar,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)


class BookLibraryView(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.presenter = None
        self._selected_book_id: str | None = None
        self._row_book_ids: dict[int, str] = {}
        self.init_ui()

    def init_ui(self) -> None:
        self.setWindowTitle("Smart Book Haven")
        self.resize(1280, 900)

        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        header = QHBoxLayout()
        self.user_info_label = QLabel("Not signed in")
        self.theme_toggle_btn = QPushButton("Light Theme")
        self.theme_toggle_btn.setObjectName("secondaryButton")
        header.addWidget(self.user_info_label)
        header.addStretch()
        header.addWidget(self.theme_toggle_btn)
        layout.addLayout(header)

        catalog_group = QGroupBox("Main Catalog")
        catalog_layout = QVBoxLayout(catalog_group)

        search_row = QHBoxLayout()
        self.search_title_input = QLineEdit()
        self.search_title_input.setPlaceholderText("Search title")
        self.search_author_input = QLineEdit()
        self.search_author_input.setPlaceholderText("Search author")
        self.search_genre_input = QLineEdit()
        self.search_genre_input.setPlaceholderText("Search genre")
        self.search_btn = QPushButton("Search")
        self.search_btn.setObjectName("secondaryButton")
        self.refresh_btn = QPushButton("Refresh")
        search_row.addWidget(self.search_title_input)
        search_row.addWidget(self.search_author_input)
        search_row.addWidget(self.search_genre_input)
        search_row.addWidget(self.search_btn)
        search_row.addWidget(self.refresh_btn)
        catalog_layout.addLayout(search_row)

        self.catalog_table = QTableWidget(0, 7)
        self.catalog_table.setAlternatingRowColors(True)
        self.catalog_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.catalog_table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.catalog_table.setHorizontalHeaderLabels(
            ["Title", "Author", "Genre", "ISBN", "Total", "Available", "Actions"]
        )
        self.catalog_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.catalog_table.horizontalHeader().setSectionResizeMode(
            6, QHeaderView.ResizeMode.ResizeToContents
        )
        self.catalog_table.verticalHeader().setVisible(False)
        catalog_layout.addWidget(self.catalog_table)
        layout.addWidget(catalog_group, stretch=1)

        actions = QHBoxLayout()
        self.add_book_btn = QPushButton("Add Book")
        self.edit_book_btn = QPushButton("Edit Book")
        self.edit_book_btn.setObjectName("secondaryButton")
        self.delete_book_btn = QPushButton("Delete Book")
        self.delete_book_btn.setObjectName("dangerButton")
        self.borrowed_books_btn = QPushButton("Borrowed Books")
        self.borrowed_books_btn.setObjectName("secondaryButton")
        self.ai_assistant_btn = QPushButton("Library AI Assistant")
        actions.addWidget(self.add_book_btn)
        actions.addWidget(self.edit_book_btn)
        actions.addWidget(self.delete_book_btn)
        actions.addWidget(self.borrowed_books_btn)
        actions.addStretch()
        actions.addWidget(self.ai_assistant_btn)
        layout.addLayout(actions)

        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.set_status("Ready")

        self.theme_toggle_btn.clicked.connect(self.on_theme_toggle_clicked)
        self.search_btn.clicked.connect(self.on_search_clicked)
        self.refresh_btn.clicked.connect(self.on_refresh_clicked)
        self.add_book_btn.clicked.connect(self.on_add_book_clicked)
        self.edit_book_btn.clicked.connect(self.on_edit_book_clicked)
        self.delete_book_btn.clicked.connect(self.on_delete_book_clicked)
        self.borrowed_books_btn.clicked.connect(self.on_borrowed_books_clicked)
        self.ai_assistant_btn.clicked.connect(self.on_ai_assistant_clicked)
        self.catalog_table.itemSelectionChanged.connect(self.on_catalog_selection_changed)
        self.catalog_table.cellDoubleClicked.connect(self.on_catalog_double_clicked)

    def set_presenter(self, presenter: object) -> None:
        self.presenter = presenter

    @Slot()
    def on_theme_toggle_clicked(self) -> None:
        if self.presenter:
            self.presenter.handle_theme_toggle()

    @Slot()
    def on_refresh_clicked(self) -> None:
        if self.presenter:
            self.presenter.handle_refresh()

    @Slot()
    def on_search_clicked(self) -> None:
        if self.presenter:
            self.presenter.handle_search(
                self.search_title_input.text(),
                self.search_author_input.text(),
                self.search_genre_input.text(),
            )

    @Slot()
    def on_add_book_clicked(self) -> None:
        if self.presenter:
            self.presenter.handle_open_create_dialog()

    @Slot()
    def on_edit_book_clicked(self) -> None:
        if self.presenter:
            self.presenter.handle_open_edit_dialog()

    @Slot()
    def on_delete_book_clicked(self) -> None:
        if self.presenter:
            self.presenter.handle_delete_book()

    @Slot()
    def on_borrowed_books_clicked(self) -> None:
        if self.presenter:
            self.presenter.handle_open_borrowed_books()

    @Slot()
    def on_ai_assistant_clicked(self) -> None:
        if self.presenter:
            self.presenter.handle_open_ai_assistant()

    @Slot()
    def on_catalog_selection_changed(self) -> None:
        row = self.catalog_table.currentRow()
        self._selected_book_id = self._row_book_ids.get(row)

    @Slot(int, int)
    def on_catalog_double_clicked(self, row: int, _column: int) -> None:
        book_id = self._row_book_ids.get(row)
        if book_id and self.presenter:
            self.presenter.handle_book_details(book_id)

    def _on_borrow_clicked(self, book_id: str) -> None:
        if self.presenter:
            self.presenter.handle_borrow(book_id)

    def get_selected_book_id(self) -> str | None:
        return self._selected_book_id

    def set_user_info(self, username: str, role: str) -> None:
        self.user_info_label.setText(f"Signed in as {username} ({role})")
        is_librarian = role == "Librarian"
        self.add_book_btn.setEnabled(is_librarian)
        self.edit_book_btn.setEnabled(is_librarian)
        self.delete_book_btn.setEnabled(is_librarian)

    def set_theme_button_label(self, dark_mode: bool) -> None:
        self.theme_toggle_btn.setText("Light Theme" if dark_mode else "Dark Theme")

    def set_status(self, message: str) -> None:
        self.status_bar.showMessage(message)

    def display_books(self, books_list: list[dict[str, object]]) -> None:
        self.catalog_table.setRowCount(0)
        self._row_book_ids.clear()
        self._selected_book_id = None
        for row_idx, book in enumerate(books_list):
            self.catalog_table.insertRow(row_idx)
            book_id = str(book.get("id", ""))
            self._row_book_ids[row_idx] = book_id
            values = [
                str(book.get("title", "")),
                str(book.get("author", "")),
                str(book.get("genre", "")),
                str(book.get("isbn", "")),
                str(book.get("total_copies", "")),
                str(book.get("available", "")),
            ]
            for col, value in enumerate(values):
                item = QTableWidgetItem(value)
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                self.catalog_table.setItem(row_idx, col, item)

            borrow_btn = QPushButton("Borrow / Assign")
            borrow_btn.clicked.connect(
                lambda _checked=False, bid=book_id: self._on_borrow_clicked(bid)
            )
            self.catalog_table.setCellWidget(row_idx, 6, borrow_btn)

    def pick_user_for_assignment(self, users: list[dict[str, str]]) -> dict[str, str] | None:
        if not users:
            return None

        dialog = QDialog(self)
        dialog.setWindowTitle("Assign Book to User")
        layout = QVBoxLayout(dialog)
        combo = QComboBox()
        for user in users:
            combo.addItem(f"{user['username']} ({user['role']})", user)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        layout.addWidget(QLabel("Select a registered user account:"))
        layout.addWidget(combo)
        layout.addWidget(buttons)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)

        if dialog.exec() != QDialog.DialogCode.Accepted:
            return None
        data = combo.currentData()
        return data if isinstance(data, dict) else None
