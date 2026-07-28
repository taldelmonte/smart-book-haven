from PySide6.QtCore import Slot
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)


class LoginView(QDialog):
    def __init__(self) -> None:
        super().__init__()
        self.presenter = None
        self.init_ui()

    def init_ui(self) -> None:
        self.setWindowTitle("Smart Book Haven - Login")
        self.setModal(True)
        self.resize(420, 260)

        layout = QVBoxLayout(self)
        intro = QLabel("Please sign in to access the library dashboard.")
        intro.setWordWrap(True)
        layout.addWidget(intro)

        tabs = QTabWidget()
        layout.addWidget(tabs)

        login_tab = QWidget()
        login_form = QFormLayout(login_tab)
        self.login_username_input = QLineEdit()
        self.login_username_input.setPlaceholderText("Username")
        self.login_password_input = QLineEdit()
        self.login_password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.login_password_input.setPlaceholderText("Password")
        login_form.addRow("Username:", self.login_username_input)
        login_form.addRow("Password:", self.login_password_input)
        tabs.addTab(login_tab, "Login")

        register_tab = QWidget()
        register_form = QFormLayout(register_tab)
        self.register_username_input = QLineEdit()
        self.register_username_input.setPlaceholderText("At least 3 characters")
        self.register_password_input = QLineEdit()
        self.register_password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.register_password_input.setPlaceholderText("At least 6 characters")
        self.register_role_input = QComboBox()
        self.register_role_input.addItems(["Reader", "Librarian"])
        register_form.addRow("Username:", self.register_username_input)
        register_form.addRow("Password:", self.register_password_input)
        register_form.addRow("Role:", self.register_role_input)
        tabs.addTab(register_tab, "Register")

        self.button_box = QDialogButtonBox()
        self.login_btn = self.button_box.addButton("Login", QDialogButtonBox.ButtonRole.AcceptRole)
        self.register_btn = self.button_box.addButton(
            "Register", QDialogButtonBox.ButtonRole.ActionRole
        )
        self.cancel_btn = self.button_box.addButton(
            "Cancel", QDialogButtonBox.ButtonRole.RejectRole
        )
        layout.addWidget(self.button_box)

        self.login_btn.clicked.connect(self.on_login_clicked)
        self.register_btn.clicked.connect(self.on_register_clicked)
        self.cancel_btn.clicked.connect(self.reject)

    def set_presenter(self, presenter: object) -> None:
        self.presenter = presenter

    @Slot()
    def on_login_clicked(self) -> None:
        if self.presenter:
            self.presenter.handle_login(
                self.login_username_input.text(),
                self.login_password_input.text(),
            )

    @Slot()
    def on_register_clicked(self) -> None:
        if self.presenter:
            self.presenter.handle_register(
                self.register_username_input.text(),
                self.register_password_input.text(),
                self.register_role_input.currentText(),
            )

    def show_error(self, message: str) -> None:
        QMessageBox.warning(self, "Authentication Failed", message)

    def show_success(self, message: str) -> None:
        QMessageBox.information(self, "Success", message)
