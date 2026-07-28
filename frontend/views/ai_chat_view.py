from PySide6.QtCore import Qt, Slot
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
)


class AiChatView(QDialog):
    def __init__(self, parent: object | None = None) -> None:
        super().__init__(parent)
        self.presenter = None
        self.init_ui()

    def init_ui(self) -> None:
        self.setWindowTitle("Library AI Assistant")
        self.resize(520, 420)

        layout = QVBoxLayout(self)
        intro = QLabel("Ask about library rules, recommendations, or catalog search.")
        intro.setWordWrap(True)
        layout.addWidget(intro)

        self.history_view = QTextEdit()
        self.history_view.setReadOnly(True)
        self.history_view.setPlaceholderText("Conversation history will appear here.")
        layout.addWidget(self.history_view)

        input_row = QHBoxLayout()
        self.message_input = QLineEdit()
        self.message_input.setPlaceholderText("Type your question...")
        self.send_btn = QPushButton("Send")
        input_row.addWidget(self.message_input)
        input_row.addWidget(self.send_btn)
        layout.addLayout(input_row)

        self.status_label = QLabel("Ready")
        layout.addWidget(self.status_label)

        self.send_btn.clicked.connect(self.on_send_clicked)
        self.message_input.returnPressed.connect(self.on_send_clicked)

    def set_presenter(self, presenter: object) -> None:
        self.presenter = presenter

    @Slot()
    def on_send_clicked(self) -> None:
        if self.presenter:
            self.presenter.handle_send_message(self.message_input.text())

    def append_message(self, role: str, content: str) -> None:
        prefix = "You" if role == "user" else "Assistant"
        self.history_view.append(f"{prefix}: {content}")

    def clear_input(self) -> None:
        self.message_input.clear()

    def set_busy(self, busy: bool) -> None:
        self.send_btn.setEnabled(not busy)
        self.message_input.setEnabled(not busy)
        self.status_label.setText("Thinking..." if busy else "Ready")
        if busy:
            self.setCursor(Qt.CursorShape.BusyCursor)
        else:
            self.unsetCursor()

    def show_error(self, message: str) -> None:
        self.status_label.setText(message)
