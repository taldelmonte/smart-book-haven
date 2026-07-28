from PySide6.QtCore import Qt, Slot
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from ui.branding import apply_window_branding


class BookFormDialog(QDialog):
    """Modal dialog for creating or editing a book."""

    def __init__(self, parent: QWidget | None = None, mode: str = "Create") -> None:
        super().__init__(parent)
        self.presenter = None
        self.mode = mode
        self.cover_image_url: str | None = None
        self.init_ui()

    def init_ui(self) -> None:
        self.setWindowTitle(f"{self.mode} Book")
        apply_window_branding(self)
        self.setModal(True)
        self.resize(760, 480)

        root = QHBoxLayout(self)

        form_panel = QGroupBox("Book Details")
        form = QFormLayout(form_panel)
        self.title_input = QLineEdit()
        self.author_input = QLineEdit()
        self.genre_input = QLineEdit()
        self.isbn_input = QLineEdit()
        self.lookup_btn = QPushButton("Lookup ISBN")
        self.lookup_btn.setObjectName("secondaryButton")
        isbn_row = QHBoxLayout()
        isbn_row.addWidget(self.isbn_input)
        isbn_row.addWidget(self.lookup_btn)
        self.year_input = QSpinBox()
        self.year_input.setRange(1000, 2100)
        self.year_input.setValue(2020)
        self.copies_input = QSpinBox()
        self.copies_input.setRange(1, 999)
        self.copies_input.setValue(1)
        form.addRow("Title:", self.title_input)
        form.addRow("Author:", self.author_input)
        form.addRow("Genre:", self.genre_input)
        form.addRow("ISBN:", isbn_row)
        form.addRow("Publication Year:", self.year_input)
        form.addRow("Total Copies:", self.copies_input)

        preview = QGroupBox("Google Books Preview")
        preview_layout = QVBoxLayout(preview)
        self.cover_label = QLabel("No cover")
        self.cover_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.cover_label.setFixedSize(140, 200)
        self.upload_cover_btn = QPushButton("Upload Cover")
        self.upload_cover_btn.setObjectName("secondaryButton")
        self.description_input = QTextEdit()
        self.description_input.setReadOnly(True)
        preview_layout.addWidget(self.cover_label)
        preview_layout.addWidget(self.upload_cover_btn)
        preview_layout.addWidget(self.description_input)

        right = QVBoxLayout()
        right.addWidget(preview)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.on_save_clicked)
        buttons.rejected.connect(self.reject)
        right.addWidget(buttons)

        root.addWidget(form_panel, stretch=2)
        root.addLayout(right, stretch=1)

        self.lookup_btn.clicked.connect(self.on_lookup_clicked)
        self.upload_cover_btn.clicked.connect(self.on_upload_cover_clicked)

    def set_presenter(self, presenter: object) -> None:
        self.presenter = presenter

    @Slot()
    def on_lookup_clicked(self) -> None:
        if self.presenter:
            self.presenter.handle_isbn_lookup(self.isbn_input.text())

    @Slot()
    def on_upload_cover_clicked(self) -> None:
        file_path, _selected_filter = QFileDialog.getOpenFileName(
            self,
            "Select Cover Image",
            "",
            "Images (*.png *.jpg *.jpeg *.webp)",
        )
        if file_path and self.presenter:
            self.presenter.handle_upload_cover(file_path)

    @Slot()
    def on_save_clicked(self) -> None:
        if self.presenter:
            self.presenter.handle_save_book(
                title=self.title_input.text(),
                author=self.author_input.text(),
                genre=self.genre_input.text(),
                isbn=self.isbn_input.text(),
                publication_year=self.year_input.value(),
                total_copies=self.copies_input.value(),
                cover_image_url=self.cover_image_url,
            )

    def fill_form(self, book: dict[str, object]) -> None:
        self.title_input.setText(str(book.get("title", "")))
        self.author_input.setText(str(book.get("author", "")))
        self.genre_input.setText(str(book.get("genre", "")))
        self.isbn_input.setText(str(book.get("isbn", "")))
        self.copies_input.setValue(int(book.get("total_copies", 1)))
        self.set_cover_image_url(book.get("cover_image_url"))

    def fill_book_metadata(self, metadata: dict[str, object]) -> None:
        title = metadata.get("title")
        author = metadata.get("author")
        genre = metadata.get("genre")
        publication_year = metadata.get("publication_year")
        description = metadata.get("description")
        if isinstance(title, str) and title.strip():
            self.title_input.setText(title.strip())
        if isinstance(author, str) and author.strip():
            self.author_input.setText(author.strip())
        if isinstance(genre, str) and genre.strip():
            self.genre_input.setText(genre.strip())
        if isinstance(publication_year, int):
            self.year_input.setValue(publication_year)
        if isinstance(description, str):
            self.description_input.setPlainText(description.strip())
        elif description is None:
            self.description_input.clear()

    def set_cover_image(self, pixmap: QPixmap | None) -> None:
        if pixmap is not None and not pixmap.isNull():
            scaled = pixmap.scaled(
                self.cover_label.size(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            self.cover_label.setPixmap(scaled)
            self.cover_label.setText("")
            return
        self.cover_label.clear()
        self.cover_label.setText("No cover")

    def set_cover_image_url(self, cover_image_url: object) -> None:
        self.cover_image_url = cover_image_url if isinstance(cover_image_url, str) else None
