from PySide6.QtCore import Qt, Slot
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ui.branding import apply_window_branding


class BorrowedBooksDialog(QDialog):
    """Modal dialog showing currently active loans."""

    def __init__(self, parent: QWidget | None = None, role: str = "Librarian") -> None:
        super().__init__(parent)
        self.presenter = None
        self._role = role
        self.setWindowTitle("Borrowed Books")
        apply_window_branding(self)
        self.setModal(True)
        self.resize(920, 480)
        self.init_ui()

    def init_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        intro = QLabel("Active loans with due dates (60-day loan period).")
        intro.setWordWrap(True)
        layout.addWidget(intro)

        self.loans_table = QTableWidget(0, 5)
        self.loans_table.setAlternatingRowColors(True)
        self.loans_table.setHorizontalHeaderLabels(
            ["Book", "User", "Borrowed At", "Due / Remaining", "Actions"]
        )
        self.loans_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.loans_table.horizontalHeader().setSectionResizeMode(
            4, QHeaderView.ResizeMode.ResizeToContents
        )
        self.loans_table.verticalHeader().setVisible(False)
        layout.addWidget(self.loans_table)

        footer = QHBoxLayout()
        self.refresh_btn = QPushButton("Refresh")
        self.refresh_btn.setObjectName("secondaryButton")
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        buttons.accepted.connect(self.accept)
        footer.addWidget(self.refresh_btn)
        footer.addStretch()
        footer.addWidget(buttons)
        layout.addLayout(footer)

        self.refresh_btn.clicked.connect(self.on_refresh_clicked)

    def set_presenter(self, presenter: object) -> None:
        self.presenter = presenter

    @Slot()
    def on_refresh_clicked(self) -> None:
        if self.presenter:
            self.presenter.handle_refresh_loans()

    def _on_return_clicked(self, loan_id: str) -> None:
        if self.presenter:
            self.presenter.handle_return(loan_id)

    def display_loans(self, loans_list: list[dict[str, object]]) -> None:
        self.loans_table.setRowCount(0)
        is_librarian = self._role == "Librarian"
        for row_idx, loan in enumerate(loans_list):
            if not loan.get("is_active"):
                continue
            self.loans_table.insertRow(row_idx)
            is_overdue = bool(loan.get("is_overdue"))
            days = loan.get("days_remaining")
            if is_overdue:
                due_text = f"OVERDUE ({abs(int(days or 0))}d)"
            elif days is not None:
                due_text = f"{int(days)} day(s) left"
            else:
                due_text = str(loan.get("due_date") or "-")

            values = [
                str(loan.get("book_title", "")),
                str(loan.get("username", "")),
                str(loan.get("borrowed_at", "")),
                due_text,
            ]
            for col, value in enumerate(values):
                item = QTableWidgetItem(value)
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                if col == 3 and is_overdue:
                    item.setForeground(QColor("#dc2626"))
                elif col == 3:
                    item.setForeground(QColor("#16a34a"))
                self.loans_table.setItem(row_idx, col, item)

            if is_librarian:
                return_btn = QPushButton("Return Book")
                return_btn.clicked.connect(
                    lambda _checked=False, loan_id=str(loan.get("id", "")): self._on_return_clicked(
                        loan_id
                    )
                )
                self.loans_table.setCellWidget(row_idx, 4, return_btn)
            else:
                label = QLabel(
                    "OVERDUE - Please Return to Branch" if is_overdue else "Return at branch"
                )
                label.setObjectName("overdueBadge" if is_overdue else "dueSoonBadge")
                label.setAlignment(Qt.AlignmentFlag.AlignCenter)
                label.setWordWrap(True)
                self.loans_table.setCellWidget(row_idx, 4, label)
