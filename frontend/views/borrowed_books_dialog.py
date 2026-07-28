from PySide6.QtCore import Slot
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

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.presenter = None
        self.setWindowTitle("Borrowed Books")
        apply_window_branding(self)
        self.setModal(True)
        self.resize(820, 480)
        self.init_ui()

    def init_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        intro = QLabel("Active loans assigned to registered users.")
        intro.setWordWrap(True)
        layout.addWidget(intro)

        self.loans_table = QTableWidget(0, 4)
        self.loans_table.setAlternatingRowColors(True)
        self.loans_table.setHorizontalHeaderLabels(["Book", "User", "Borrowed At", "Actions"])
        self.loans_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.loans_table.horizontalHeader().setSectionResizeMode(
            3, QHeaderView.ResizeMode.ResizeToContents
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
        for row_idx, loan in enumerate(loans_list):
            self.loans_table.insertRow(row_idx)
            self.loans_table.setItem(row_idx, 0, QTableWidgetItem(str(loan.get("book_title", ""))))
            self.loans_table.setItem(row_idx, 1, QTableWidgetItem(str(loan.get("username", ""))))
            self.loans_table.setItem(row_idx, 2, QTableWidgetItem(str(loan.get("borrowed_at", ""))))
            if loan.get("is_active"):
                return_btn = QPushButton("Return Book")
                return_btn.clicked.connect(
                    lambda _checked=False, loan_id=str(loan.get("id", "")): self._on_return_clicked(
                        loan_id
                    )
                )
                self.loans_table.setCellWidget(row_idx, 3, return_btn)
