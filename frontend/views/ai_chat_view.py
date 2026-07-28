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

from ui.branding import apply_window_branding


class AiChatView(QDialog):
    def __init__(self, parent: object | None = None) -> None:
        super().__init__(parent)
        self.presenter = None
        self.init_ui()

    def init_ui(self) -> None:
        self.setWindowTitle("Library AI Assistant")
        apply_window_branding(self)
        self.resize(460, 560)
        self.setObjectName("aiChatDialog")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 18)
        layout.setSpacing(12)
        title = QLabel("Library assistant")
        title.setObjectName("chatTitle")
        layout.addWidget(title)
        intro = QLabel("Ask for recommendations, catalog help, or library rules.")
        intro.setObjectName("mutedLabel")
        intro.setWordWrap(True)
        layout.addWidget(intro)

        self.history_view = QTextEdit()
        self.history_view.setObjectName("chatHistory")
        self.history_view.setReadOnly(True)
        self.history_view.setPlaceholderText("Conversation history will appear here.")
        layout.addWidget(self.history_view)

        input_row = QHBoxLayout()
        self.message_input = QLineEdit()
        self.message_input.setPlaceholderText("Type your question...")
        self.send_btn = QPushButton("Send")
        self.send_btn.setObjectName("chatSendButton")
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
        label = "You" if role == "user" else "Assistant"
        self.history_view.append(f"<b>{label}</b><br>{content}<br>")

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
