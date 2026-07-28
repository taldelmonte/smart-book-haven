from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from ui.branding import apply_window_branding


class BookDetailsDialog(QDialog):
    """Full book details window opened via double-click."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Book Details")
        apply_window_branding(self)
        self.resize(720, 520)
        self.init_ui()

    def init_ui(self) -> None:
        layout = QHBoxLayout(self)

        left = QVBoxLayout()
        self.cover_label = QLabel("No cover")
        self.cover_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.cover_label.setFixedSize(220, 320)
        self.cover_label.setStyleSheet("border: 1px solid #334155; border-radius: 8px;")
        left.addWidget(self.cover_label)
        left.addStretch()

        right = QVBoxLayout()
        form = QFormLayout()
        self.title_label = QLabel("-")
        self.author_label = QLabel("-")
        self.genre_label = QLabel("-")
        self.isbn_label = QLabel("-")
        self.availability_label = QLabel("-")
        self.copies_label = QLabel("-")
        form.addRow("Title:", self.title_label)
        form.addRow("Author:", self.author_label)
        form.addRow("Genre:", self.genre_label)
        form.addRow("ISBN:", self.isbn_label)
        form.addRow("Availability:", self.availability_label)
        form.addRow("Copies:", self.copies_label)
        right.addLayout(form)

        right.addWidget(QLabel("Description"))
        self.description_input = QTextEdit()
        self.description_input.setReadOnly(True)
        right.addWidget(self.description_input)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        buttons.accepted.connect(self.accept)
        right.addWidget(buttons)

        layout.addLayout(left)
        layout.addLayout(right, stretch=1)

    def populate(
        self,
        book: dict[str, object],
        description: str | None = None,
        cover_pixmap: QPixmap | None = None,
    ) -> None:
        self.title_label.setText(str(book.get("title", "")))
        self.author_label.setText(str(book.get("author", "")))
        self.genre_label.setText(str(book.get("genre", "")))
        self.isbn_label.setText(str(book.get("isbn", "")))
        available = int(book.get("available", 0))
        total = int(book.get("total_copies", 0))
        status = "Available" if available > 0 else "Unavailable"
        self.availability_label.setText(status)
        self.copies_label.setText(f"{available} / {total}")
        self.description_input.setPlainText(description or "No description available.")

        if cover_pixmap is not None and not cover_pixmap.isNull():
            scaled = cover_pixmap.scaled(
                self.cover_label.size(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            self.cover_label.setPixmap(scaled)
            self.cover_label.setText("")
        else:
            self.cover_label.clear()
            self.cover_label.setText("No cover")
