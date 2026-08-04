from PySide6.QtCore import Qt, Slot
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from ui.branding import apply_window_branding, logo_pixmap


class LoginView(QDialog):
    """Portal-aware login/register dialog for Reader and Librarian flows."""

    def __init__(self) -> None:
        super().__init__()
        self.presenter = None
        self.selected_portal: str | None = None
        self.init_ui()

    def init_ui(self) -> None:
        self.setWindowTitle("Smart Book Haven - Welcome")
        apply_window_branding(self)
        self.setModal(True)
        self.resize(560, 520)
        self.setMinimumWidth(520)

        root = QVBoxLayout(self)
        root.setContentsMargins(28, 28, 28, 24)
        root.setSpacing(16)

        logo = QLabel()
        logo.setObjectName("loginLogo")
        logo.setPixmap(logo_pixmap(72))
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title = QLabel("Smart Book Haven")
        title.setObjectName("brandLabel")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setWordWrap(True)
        root.addWidget(logo)
        root.addWidget(title)

        self.stack = QStackedWidget()
        root.addWidget(self.stack, stretch=1)

        self._build_portal_page()
        self._build_auth_page()

        footer = QHBoxLayout()
        self.back_btn = QPushButton("Back")
        self.back_btn.setObjectName("secondaryButton")
        self.back_btn.setVisible(False)
        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.setObjectName("secondaryButton")
        footer.addWidget(self.back_btn)
        footer.addStretch()
        footer.addWidget(self.cancel_btn)
        root.addLayout(footer)

        self.back_btn.clicked.connect(self.on_back_clicked)
        self.cancel_btn.clicked.connect(self.reject)

    def _build_portal_page(self) -> None:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(14)

        intro = QLabel("Choose your portal to continue.")
        intro.setObjectName("mutedLabel")
        intro.setAlignment(Qt.AlignmentFlag.AlignCenter)
        intro.setWordWrap(True)
        layout.addWidget(intro)

        reader_card = self._make_portal_card(
            "User / Reader Portal",
            "Sign in or register as a library customer to browse the catalog, wishlist books, and track your loans.",
            "Continue as User",
            self.on_reader_portal_clicked,
        )
        staff_card = self._make_portal_card(
            "Library Staff Portal",
            "Staff access for catalog management, loan assignment, and branch operations.",
            "Continue as Library",
            self.on_staff_portal_clicked,
        )
        layout.addWidget(reader_card)
        layout.addWidget(staff_card)
        layout.addStretch()
        self.stack.addWidget(page)

    def _make_portal_card(
        self,
        title: str,
        description: str,
        button_text: str,
        callback: object,
    ) -> QFrame:
        card = QFrame()
        card.setObjectName("portalCard")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(10)
        heading = QLabel(title)
        heading.setObjectName("pageTitle")
        heading.setWordWrap(True)
        body = QLabel(description)
        body.setObjectName("mutedLabel")
        body.setWordWrap(True)
        button = QPushButton(button_text)
        button.setMinimumHeight(42)
        button.clicked.connect(callback)
        layout.addWidget(heading)
        layout.addWidget(body)
        layout.addWidget(button)
        return card

    def _build_auth_page(self) -> None:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(12)

        self.portal_badge = QLabel("")
        self.portal_badge.setObjectName("userBadge")
        self.portal_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.portal_badge)

        self.tabs = QTabWidget()
        self.tabs.setObjectName("authTabs")
        layout.addWidget(self.tabs)

        login_tab = QWidget()
        login_form = QFormLayout(login_tab)
        login_form.setContentsMargins(14, 14, 14, 14)
        login_form.setSpacing(12)
        self.login_hint = QLabel("")
        self.login_hint.setObjectName("mutedLabel")
        self.login_hint.setWordWrap(True)
        login_form.addRow(self.login_hint)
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
        self.tabs.addTab(login_tab, "Login")

        register_tab = QWidget()
        register_form = QFormLayout(register_tab)
        register_form.setContentsMargins(14, 14, 14, 14)
        register_form.setSpacing(12)
        self.register_hint = QLabel("")
        self.register_hint.setObjectName("mutedLabel")
        self.register_hint.setWordWrap(True)
        register_form.addRow(self.register_hint)
        self.register_username_input = QLineEdit()
        self.register_username_input.setPlaceholderText("At least 3 characters")
        self.register_username_input.setMinimumHeight(40)
        self.register_password_input = QLineEdit()
        self.register_password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.register_password_input.setPlaceholderText("At least 6 characters")
        self.register_password_input.setMinimumHeight(40)
        self._add_password_visibility_toggle(self.register_password_input)
        register_form.addRow("Username:", self.register_username_input)
        register_form.addRow("Password:", self.register_password_input)
        self.register_btn = QPushButton("Create account")
        self.register_btn.setObjectName("secondaryButton")
        self.register_btn.setMinimumHeight(42)
        register_form.addRow(self.register_btn)
        self._register_tab_index = self.tabs.addTab(register_tab, "Register")

        self.login_btn.clicked.connect(self.on_login_clicked)
        self.register_btn.clicked.connect(self.on_register_clicked)
        self.login_password_input.returnPressed.connect(self.on_login_clicked)
        self.register_password_input.returnPressed.connect(self.on_register_clicked)
        self.stack.addWidget(page)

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
    def on_reader_portal_clicked(self) -> None:
        self._open_portal("Reader")

    @Slot()
    def on_staff_portal_clicked(self) -> None:
        self._open_portal("Librarian")

    def _open_portal(self, portal: str) -> None:
        self.selected_portal = portal
        if portal == "Reader":
            self.portal_badge.setText("User / Reader Portal")
            self.login_hint.setText("Sign in with your customer account.")
            self.register_hint.setText("Create a personal reader account to browse and track loans.")
            self.tabs.setTabVisible(self._register_tab_index, True)
            self.register_btn.setText("Create Reader account")
        else:
            self.portal_badge.setText("Library Staff Portal")
            self.login_hint.setText("Staff sign-in for librarians and branch administrators.")
            self.register_hint.setText("Staff accounts are provisioned by the library. Use your assigned credentials.")
            self.tabs.setTabVisible(self._register_tab_index, False)
            self.register_btn.setText("Create Staff account")
        self.tabs.setCurrentIndex(0)
        self.stack.setCurrentIndex(1)
        self.back_btn.setVisible(True)

    @Slot()
    def on_back_clicked(self) -> None:
        self.selected_portal = None
        self.stack.setCurrentIndex(0)
        self.back_btn.setVisible(False)

    @Slot()
    def on_login_clicked(self) -> None:
        if self.presenter and self.selected_portal:
            self.presenter.handle_login(
                self.login_username_input.text(),
                self.login_password_input.text(),
                expected_role=self.selected_portal,
            )

    @Slot()
    def on_register_clicked(self) -> None:
        if self.presenter and self.selected_portal:
            self.presenter.handle_register(
                self.register_username_input.text(),
                self.register_password_input.text(),
                role=self.selected_portal,
            )

    def show_error(self, message: str) -> None:
        QMessageBox.warning(self, "Authentication Failed", message)

    def show_success(self, message: str) -> None:
        QMessageBox.information(self, "Success", message)
