from PySide6.QtCore import Slot
from PySide6.QtWidgets import (
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QSpinBox,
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
        self.init_ui()

    def init_ui(self) -> None:
        self.setWindowTitle("Smart Book Haven - Library Dashboard (Milestone 3)")
        self.resize(960, 640)

        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        main_layout = QVBoxLayout(main_widget)

        search_group = QGroupBox("Search Catalog (Query Path)")
        search_layout = QHBoxLayout(search_group)
        self.search_title_input = QLineEdit()
        self.search_title_input.setPlaceholderText("Title filter")
        self.search_author_input = QLineEdit()
        self.search_author_input.setPlaceholderText("Author filter")
        self.search_genre_input = QLineEdit()
        self.search_genre_input.setPlaceholderText("Genre filter")
        self.search_btn = QPushButton("Search")
        self.refresh_btn = QPushButton("Load All Books")
        search_layout.addWidget(self.search_title_input)
        search_layout.addWidget(self.search_author_input)
        search_layout.addWidget(self.search_genre_input)
        search_layout.addWidget(self.search_btn)
        search_layout.addWidget(self.refresh_btn)
        main_layout.addWidget(search_group)

        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels(
            ["Book ID", "Title", "Author", "Genre", "ISBN", "Total", "Available"]
        )
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        main_layout.addWidget(self.table)

        command_group = QGroupBox("Add Book (Command Path)")
        form_layout = QFormLayout(command_group)
        self.title_input = QLineEdit()
        self.author_input = QLineEdit()
        self.genre_input = QLineEdit()
        self.isbn_input = QLineEdit()
        self.year_input = QSpinBox()
        self.year_input.setRange(1000, 2100)
        self.year_input.setValue(2020)
        self.copies_input = QSpinBox()
        self.copies_input.setRange(1, 999)
        self.copies_input.setValue(1)
        self.add_btn = QPushButton("Create Book & Append Event")
        form_layout.addRow("Title:", self.title_input)
        form_layout.addRow("Author:", self.author_input)
        form_layout.addRow("Genre:", self.genre_input)
        form_layout.addRow("ISBN:", self.isbn_input)
        form_layout.addRow("Publication Year:", self.year_input)
        form_layout.addRow("Total Copies:", self.copies_input)
        form_layout.addRow(self.add_btn)
        main_layout.addWidget(command_group)

        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.set_status("Ready. Start the FastAPI server on http://127.0.0.1:8000")

        self.refresh_btn.clicked.connect(self.on_refresh_clicked)
        self.search_btn.clicked.connect(self.on_search_clicked)
        self.add_btn.clicked.connect(self.on_add_clicked)

    def set_presenter(self, presenter: object) -> None:
        self.presenter = presenter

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
    def on_add_clicked(self) -> None:
        if not self.presenter:
            return
        self.presenter.handle_add_book(
            title=self.title_input.text(),
            author=self.author_input.text(),
            genre=self.genre_input.text(),
            isbn=self.isbn_input.text(),
            publication_year=self.year_input.value(),
            total_copies=self.copies_input.value(),
        )

    def clear_add_form(self) -> None:
        self.title_input.clear()
        self.author_input.clear()
        self.genre_input.clear()
        self.isbn_input.clear()
        self.year_input.setValue(2020)
        self.copies_input.setValue(1)

    def set_status(self, message: str) -> None:
        self.status_bar.showMessage(message)

    def display_books(self, books_list: list[dict[str, object]]) -> None:
        self.table.setRowCount(0)
        for row_idx, book in enumerate(books_list):
            self.table.insertRow(row_idx)
            self.table.setItem(row_idx, 0, QTableWidgetItem(str(book.get("id", ""))))
            self.table.setItem(row_idx, 1, QTableWidgetItem(str(book.get("title", ""))))
            self.table.setItem(row_idx, 2, QTableWidgetItem(str(book.get("author", ""))))
            self.table.setItem(row_idx, 3, QTableWidgetItem(str(book.get("genre", ""))))
            self.table.setItem(row_idx, 4, QTableWidgetItem(str(book.get("isbn", ""))))
            self.table.setItem(row_idx, 5, QTableWidgetItem(str(book.get("total_copies", ""))))
            self.table.setItem(row_idx, 6, QTableWidgetItem(str(book.get("available", ""))))

        if not books_list:
            self.set_status("No books found.")
