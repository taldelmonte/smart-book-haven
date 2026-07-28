from PySide6.QtCore import Qt, Slot
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from ui.branding import apply_window_branding, logo_pixmap


class LoginView(QDialog):
    def __init__(self) -> None:
        super().__init__()
        self.presenter = None
        self.init_ui()

    def init_ui(self) -> None:
        self.setWindowTitle("Smart Book Haven - Login")
        apply_window_branding(self)
        self.setModal(True)
        self.resize(520, 430)
        self.setMinimumWidth(500)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 28, 28, 24)
        layout.setSpacing(18)

        card = QFrame()
        card.setObjectName("statCard")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(24, 24, 24, 20)
        card_layout.setSpacing(18)
        layout.addWidget(card)

        title = QLabel("Smart Book Haven")
        title.setObjectName("brandLabel")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo = QLabel()
        logo.setObjectName("loginLogo")
        logo.setPixmap(logo_pixmap(72))
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card_layout.addWidget(logo)
        card_layout.addWidget(title)

        intro = QLabel("Choose how you want to continue into the library dashboard.")
        intro.setObjectName("mutedLabel")
        intro.setAlignment(Qt.AlignmentFlag.AlignCenter)
        intro.setWordWrap(True)
        card_layout.addWidget(intro)

        tabs = QTabWidget()
        tabs.setObjectName("authTabs")
        card_layout.addWidget(tabs)

        login_tab = QWidget()
        login_form = QFormLayout(login_tab)
        login_form.setContentsMargins(18, 18, 18, 18)
        login_form.setSpacing(14)
        login_form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)

        login_hint = QLabel("Use your existing account to access saved books and loans.")
        login_hint.setObjectName("mutedLabel")
        login_hint.setWordWrap(True)
        login_form.addRow(login_hint)

        self.login_username_input = QLineEdit()
        self.login_username_input.setPlaceholderText("Username")
        self.login_username_input.setMinimumHeight(40)
        self.login_password_input = QLineEdit()
        self.login_password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.login_password_input.setPlaceholderText("Password")
        self.login_password_input.setMinimumHeight(40)
        self._add_password_visibility_toggle(self.login_password_input)
        login_form.addRow("Username:", self.login_username_input)
        login_form.addRow("Password:", self.login_password_input)

        self.login_btn = QPushButton("Sign in")
        self.login_btn.setMinimumHeight(42)
        login_form.addRow(self.login_btn)
        tabs.addTab(login_tab, "Login")

        register_tab = QWidget()
        register_form = QFormLayout(register_tab)
        register_form.setContentsMargins(18, 18, 18, 18)
        register_form.setSpacing(14)
        register_form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)

        register_hint = QLabel("Create a new account and select the role that matches your library use.")
        register_hint.setObjectName("mutedLabel")
        register_hint.setWordWrap(True)
        register_form.addRow(register_hint)

        self.register_username_input = QLineEdit()
        self.register_username_input.setPlaceholderText("At least 3 characters")
        self.register_username_input.setMinimumHeight(40)
        self.register_password_input = QLineEdit()
        self.register_password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.register_password_input.setPlaceholderText("At least 6 characters")
        self.register_password_input.setMinimumHeight(40)
        self._add_password_visibility_toggle(self.register_password_input)
        self.register_role_input = QComboBox()
        self.register_role_input.addItems(["Reader", "Librarian"])
        self.register_role_input.setMinimumHeight(40)
        register_form.addRow("Username:", self.register_username_input)
        register_form.addRow("Password:", self.register_password_input)
        register_form.addRow("Role:", self.register_role_input)

        self.register_btn = QPushButton("Create account")
        self.register_btn.setObjectName("secondaryButton")
        self.register_btn.setMinimumHeight(42)
        register_form.addRow(self.register_btn)
        tabs.addTab(register_tab, "Register")

        footer = QHBoxLayout()
        footer.addStretch()
        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.setObjectName("secondaryButton")
        self.cancel_btn.setMinimumWidth(110)
        footer.addWidget(self.cancel_btn)
        card_layout.addLayout(footer)

        self.setStyleSheet(
            """
            QTabWidget#authTabs::pane {
                margin-top: 4px;
            }
            QTabWidget#authTabs QLabel#mutedLabel {
                padding-bottom: 4px;
            }
            """
        )

        self.login_btn.clicked.connect(self.on_login_clicked)
        self.register_btn.clicked.connect(self.on_register_clicked)
        self.cancel_btn.clicked.connect(self.reject)
        self.login_password_input.returnPressed.connect(self.on_login_clicked)
        self.register_password_input.returnPressed.connect(self.on_register_clicked)

    @staticmethod
    def _add_password_visibility_toggle(password_input: QLineEdit) -> None:
        toggle_action = QAction("Show password", password_input)
        toggle_action.setCheckable(True)
        toggle_action.setToolTip("Show or hide password")
        toggle_action.toggled.connect(
            lambda visible: password_input.setEchoMode(
                QLineEdit.EchoMode.Normal if visible else QLineEdit.EchoMode.Password
            )
        )
        password_input.addAction(toggle_action, QLineEdit.ActionPosition.TrailingPosition)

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
