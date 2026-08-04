from PySide6.QtCore import QRect, QSize, Qt, QTimer, QUrl, Signal, Slot
from PySide6.QtGui import QColor, QFont, QMouseEvent, QPainter, QPixmap
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest
from PySide6.QtCharts import QBarCategoryAxis, QBarSeries, QBarSet, QChart, QChartView, QPieSeries, QValueAxis
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMainWindow,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSpinBox,
    QStackedWidget,
    QStatusBar,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ui.branding import apply_window_branding, logo_pixmap


class _ClickableBookCard(QFrame):
    """Compact recommendation card that emits clicked on mouse press."""

    clicked = Signal()

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)


class _SelectableBookCard(QFrame):
    """Catalog book card that selects itself on left-click."""

    selected = Signal(str)

    def __init__(self, book_id: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._book_id = book_id

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self._book_id:
            self.selected.emit(self._book_id)
        super().mousePressEvent(event)


class _AssignCustomerDialog(QDialog):
    """Assign dialog with busy/loading state while the API call runs."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Assign Book to Customer")
        apply_window_branding(self)
        self._submit_handler: object | None = None
        self._accepted_username = ""

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Enter the customer's username:"))
        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("Username")
        layout.addWidget(self.username_input)

        self.status_label = QLabel("")
        self.status_label.setObjectName("mutedLabel")
        self.status_label.setVisible(False)
        layout.addWidget(self.status_label)

        self.loading_bar = QProgressBar()
        self.loading_bar.setRange(0, 0)
        self.loading_bar.setTextVisible(False)
        self.loading_bar.setFixedHeight(6)
        self.loading_bar.setVisible(False)
        layout.addWidget(self.loading_bar)

        self.buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        self.ok_button = self.buttons.button(QDialogButtonBox.StandardButton.Ok)
        self.cancel_button = self.buttons.button(QDialogButtonBox.StandardButton.Cancel)
        if self.ok_button is not None:
            self.ok_button.setText("Assign")
        layout.addWidget(self.buttons)
        self.buttons.accepted.connect(self._on_accepted)
        self.buttons.rejected.connect(self.reject)
        self.username_input.returnPressed.connect(self._on_accepted)
        self.username_input.setFocus()

    def set_submit_handler(self, handler: object) -> None:
        self._submit_handler = handler

    def username(self) -> str:
        return self._accepted_username or self.username_input.text().strip()

    def set_busy(self, busy: bool) -> None:
        self.username_input.setEnabled(not busy)
        if self.ok_button is not None:
            self.ok_button.setEnabled(not busy)
            self.ok_button.setText("Assigning..." if busy else "Assign")
        if self.cancel_button is not None:
            self.cancel_button.setEnabled(not busy)
        self.loading_bar.setVisible(busy)
        self.status_label.setVisible(busy)
        if busy:
            self.status_label.setText("Assigning book, please wait…")
            self.setCursor(Qt.CursorShape.WaitCursor)
        else:
            self.status_label.setText("")
            self.unsetCursor()

    def _on_accepted(self) -> None:
        username = self.username_input.text().strip()
        if not username:
            self.status_label.setVisible(True)
            self.status_label.setText("Customer username is required.")
            return
        self._accepted_username = username
        if callable(self._submit_handler):
            self.set_busy(True)
            self._submit_handler(username, self)
            return
        self.accept()


class BookLibraryView(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.presenter = None
        self._selected_book_id: str | None = None
        self._row_book_ids: dict[int, str] = {}
        self._all_books: list[dict[str, object]] = []
        self._filtered_books: list[dict[str, object]] = []
        self._book_cards: dict[str, QFrame] = {}
        self._cover_pixmaps: dict[str, QPixmap] = {}
        self._cover_labels: dict[str, list[QLabel]] = {}
        self._cover_queue: list[str] = []
        self._cover_inflight: set[str] = set()
        self._cover_failures: set[str] = set()
        self._cover_concurrency_limit = 4
        self._catalog_total = 0
        self._catalog_offset = 0
        self._catalog_limit = 24
        self._catalog_filter_timer = QTimer(self)
        self._catalog_filter_timer.setSingleShot(True)
        self._catalog_filter_timer.setInterval(250)
        self._catalog_resize_timer = QTimer(self)
        self._catalog_resize_timer.setSingleShot(True)
        self._catalog_resize_timer.setInterval(180)
        self._cover_manager = QNetworkAccessManager(self)
        self._all_loans: list[dict[str, object]] = []
        self._current_role = "Reader"
        self._librarian_branch_id: str | None = None
        self._librarian_branch_name: str | None = None
        self._catalog_borrow_visible = False
        self._catalog_wishlist_visible = False
        self._wishlist_ids: set[str] = set()
        self._stat_captions: dict[str, QLabel] = {}
        self.init_ui()

    def init_ui(self) -> None:
        self.setWindowTitle("Smart Book Haven")
        apply_window_branding(self)
        self.resize(1360, 920)

        root = QWidget()
        self.setCentralWidget(root)
        self._root = root
        shell = QHBoxLayout(root)
        shell.setContentsMargins(0, 0, 0, 0)
        shell.setSpacing(0)

        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(230)
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(18, 24, 18, 24)
        sidebar_layout.setSpacing(12)

        brand = QLabel("Smart Book Haven")
        brand.setObjectName("brandLabel")
        brand.setWordWrap(True)
        brand.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        brand_icon = QLabel()
        brand_icon.setObjectName("brandIcon")
        brand_icon.setPixmap(logo_pixmap(36))
        brand_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        brand_box = QHBoxLayout()
        brand_box.setSpacing(8)
        brand_box.setContentsMargins(0, 0, 0, 8)
        brand_box.addWidget(brand_icon, 0, Qt.AlignmentFlag.AlignTop)
        brand_box.addWidget(brand, 1)
        sidebar_layout.addLayout(brand_box)
        self.dashboard_nav_btn = QPushButton("Dashboard")
        self.catalog_nav_btn = QPushButton("Catalog")
        self.loans_nav_btn = QPushButton("Loans")
        for button in (
            self.dashboard_nav_btn,
            self.catalog_nav_btn,
            self.loans_nav_btn,
        ):
            button.setObjectName("navButton")
            sidebar_layout.addWidget(button)
        sidebar_layout.addStretch()
        self.theme_toggle_btn = QPushButton("Light Theme")
        self.theme_toggle_btn.setObjectName("secondaryButton")
        self.switch_account_btn = QPushButton("Switch Account")
        self.switch_account_btn.setObjectName("secondaryButton")
        self.logout_btn = QPushButton("Logout")
        self.logout_btn.setObjectName("dangerButton")
        sidebar_layout.addWidget(self.theme_toggle_btn)
        sidebar_layout.addWidget(self.switch_account_btn)
        sidebar_layout.addWidget(self.logout_btn)
        shell.addWidget(sidebar)

        content = QVBoxLayout()
        content.setContentsMargins(24, 22, 24, 18)
        content.setSpacing(18)
        shell.addLayout(content, stretch=1)

        header = QFrame()
        header.setObjectName("topHeader")
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(18, 14, 18, 14)
        title_box = QVBoxLayout()
        self.page_title_label = QLabel("Dashboard")
        self.page_title_label.setObjectName("pageTitle")
        self.page_subtitle_label = QLabel("Library overview and activity")
        self.page_subtitle_label.setObjectName("mutedLabel")
        title_box.addWidget(self.page_title_label)
        title_box.addWidget(self.page_subtitle_label)
        self.user_info_label = QLabel("Not signed in")
        self.user_info_label.setObjectName("userBadge")
        header_layout.addLayout(title_box)
        header_layout.addStretch()
        header_layout.addWidget(self.user_info_label)
        content.addWidget(header)

        self.pages = QStackedWidget()
        content.addWidget(self.pages, stretch=1)
        self._build_dashboard_page()
        self._build_catalog_page()
        self._build_loans_page()

        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.set_status("Ready")
        self.chat_fab = QPushButton("AI")
        self.chat_fab.setObjectName("chatFab")
        self.chat_fab.setToolTip("Open AI library assistant")
        self.chat_fab.setAccessibleName("Open AI library assistant")
        self.chat_fab.setParent(root)
        self.chat_fab.setFixedSize(58, 58)
        self.chat_fab.show()
        self._position_chat_fab()

        self.dashboard_nav_btn.clicked.connect(self.on_dashboard_nav_clicked)
        self.catalog_nav_btn.clicked.connect(self.on_catalog_nav_clicked)
        self.loans_nav_btn.clicked.connect(self.on_loans_nav_clicked)
        self.theme_toggle_btn.clicked.connect(self.on_theme_toggle_clicked)
        self.search_btn.clicked.connect(self.on_search_clicked)
        self.refresh_btn.clicked.connect(self.on_refresh_clicked)
        self.add_book_btn.clicked.connect(self.on_add_book_clicked)
        self.edit_book_btn.clicked.connect(self.on_edit_book_clicked)
        self.delete_book_btn.clicked.connect(self.on_delete_book_clicked)
        self.chat_fab.clicked.connect(self.on_ai_assistant_clicked)
        self.loans_refresh_btn.clicked.connect(self.on_refresh_loans_clicked)
        self.logout_btn.clicked.connect(self.on_logout_clicked)
        self.switch_account_btn.clicked.connect(self.on_logout_clicked)
        self.availability_filter.currentIndexChanged.connect(self._apply_catalog_filters)
        self.branch_filter.currentIndexChanged.connect(self._apply_catalog_filters)
        self.min_available_filter.valueChanged.connect(self._apply_catalog_filters)
        self.catalog_sort_filter.currentIndexChanged.connect(self._apply_catalog_filters)
        self.search_title_input.textChanged.connect(self._schedule_catalog_filter)
        self.search_author_input.textChanged.connect(self._schedule_catalog_filter)
        self.search_genre_input.textChanged.connect(self._schedule_catalog_filter)
        self._catalog_filter_timer.timeout.connect(self._apply_catalog_filters)
        self._catalog_resize_timer.timeout.connect(self._render_catalog_cards)
        self.clear_catalog_filters_btn.clicked.connect(self.on_clear_catalog_filters_clicked)
        self.filter_toggle_btn.clicked.connect(self.on_filter_toggle_clicked)
        self.catalog_previous_btn.clicked.connect(self.on_catalog_previous_clicked)
        self.catalog_next_btn.clicked.connect(self.on_catalog_next_clicked)
        self.loan_status_filter.currentIndexChanged.connect(self._apply_loan_filters)
        self.loan_search_input.textChanged.connect(self._apply_loan_filters)

    def resizeEvent(self, event: object) -> None:
        super().resizeEvent(event)
        self._position_chat_fab()
        if hasattr(self, "catalog_scroll") and self._filtered_books:
            self._catalog_resize_timer.start()

    def _position_chat_fab(self) -> None:
        if not hasattr(self, "chat_fab") or not hasattr(self, "_root"):
            return
        # Bottom-right, raised above catalog pagination (Next / Previous).
        margin_right = 28
        margin_above_pagination = 102
        self.chat_fab.move(
            self._root.width() - self.chat_fab.width() - margin_right,
            self._root.height() - self.chat_fab.height() - margin_above_pagination,
        )
        self.chat_fab.raise_()

    def _build_dashboard_page(self) -> None:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(16)

        self.stat_cards: dict[str, QLabel] = {}
        cards = QGridLayout()
        for index, (key, label) in enumerate(
            (
                ("primary", "Total Books"),
                ("secondary", "Available Copies"),
                ("tertiary", "Active Loans"),
                ("quaternary", "Users"),
            )
        ):
            card = QFrame()
            card.setObjectName("statCard")
            card_layout = QVBoxLayout(card)
            value = QLabel("—")
            value.setObjectName("statValue")
            caption = QLabel(label)
            caption.setObjectName("mutedLabel")
            card_layout.addWidget(value)
            card_layout.addWidget(caption)
            self.stat_cards[key] = value
            self._stat_captions[key] = caption
            cards.addWidget(card, 0, index)
        layout.addLayout(cards)

        self.dashboard_loading_label = QLabel("Loading dashboard data…")
        self.dashboard_loading_label.setObjectName("mutedLabel")
        self.dashboard_loading_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.dashboard_loading_label.setVisible(False)
        layout.addWidget(self.dashboard_loading_label)

        self.dashboard_loading_bar = QProgressBar()
        self.dashboard_loading_bar.setRange(0, 0)
        self.dashboard_loading_bar.setTextVisible(False)
        self.dashboard_loading_bar.setFixedHeight(6)
        self.dashboard_loading_bar.setVisible(False)
        layout.addWidget(self.dashboard_loading_bar)

        self.reading_goal_group = QGroupBox("Reading Goal")
        self.reading_goal_group.setVisible(False)
        goal_layout = QVBoxLayout(self.reading_goal_group)
        self.reading_goal_label = QLabel("0 / 12 books this year")
        self.reading_goal_label.setObjectName("mutedLabel")
        self.reading_goal_bar = QProgressBar()
        self.reading_goal_bar.setObjectName("readingGoalBar")
        self.reading_goal_bar.setRange(0, 100)
        self.reading_goal_bar.setValue(0)
        self.reading_goal_bar.setFormat("%p%")
        goal_layout.addWidget(self.reading_goal_label)
        goal_layout.addWidget(self.reading_goal_bar)
        layout.addWidget(self.reading_goal_group)

        chart_row = QHBoxLayout()
        self.genre_chart_container = QGroupBox("Genre Distribution")
        self.genre_chart_layout = QVBoxLayout(self.genre_chart_container)
        self.status_chart_container = QGroupBox("Availability / Activity")
        self.status_chart_layout = QVBoxLayout(self.status_chart_container)
        chart_row.addWidget(self.genre_chart_container)
        chart_row.addWidget(self.status_chart_container)
        layout.addLayout(chart_row, stretch=1)

        self.recommendations_group = QGroupBox("Recommended for You")
        self.recommendations_group.setVisible(False)
        recommendations_layout = QVBoxLayout(self.recommendations_group)
        recommendations_layout.setContentsMargins(10, 10, 10, 10)
        recommendations_layout.setSpacing(8)
        self.recommendations_scroll = QScrollArea()
        self.recommendations_scroll.setWidgetResizable(True)
        self.recommendations_scroll.setFixedHeight(118)
        self.recommendations_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.recommendations_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.recommendations_host = QWidget()
        self.recommendations_row = QHBoxLayout(self.recommendations_host)
        self.recommendations_row.setContentsMargins(2, 2, 2, 2)
        self.recommendations_row.setSpacing(8)
        self.recommendations_scroll.setWidget(self.recommendations_host)
        recommendations_layout.addWidget(self.recommendations_scroll)
        layout.addWidget(self.recommendations_group)
        self.pages.addWidget(page)

    def _build_catalog_page(self) -> None:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(14)

        hero = QFrame()
        hero.setObjectName("catalogHero")
        hero_layout = QHBoxLayout(hero)
        hero_layout.setContentsMargins(22, 18, 22, 18)
        hero_copy = QVBoxLayout()
        hero_title = QLabel("Discover your next book")
        hero_title.setObjectName("heroTitle")
        hero_subtitle = QLabel(
            "Browse covers, filter availability, and manage the catalog from one polished library storefront."
        )
        hero_subtitle.setObjectName("mutedLabel")
        hero_subtitle.setWordWrap(True)
        hero_copy.addWidget(hero_title)
        hero_copy.addWidget(hero_subtitle)
        self.catalog_count_label = QLabel("0 books")
        self.catalog_count_label.setObjectName("countPill")
        hero_layout.addLayout(hero_copy, stretch=1)
        hero_layout.addWidget(self.catalog_count_label)
        layout.addWidget(hero)

        catalog_body = QHBoxLayout()
        catalog_body.setSpacing(16)
        self.filter_drawer = QFrame()
        self.filter_drawer.setObjectName("filterDrawer")
        self.filter_drawer.setFixedWidth(270)
        filters_layout = QVBoxLayout(self.filter_drawer)
        filters_layout.setContentsMargins(16, 16, 16, 16)
        filters_layout.setSpacing(12)
        filter_title = QLabel("Refine catalog")
        filter_title.setObjectName("filterTitle")
        filters_layout.addWidget(filter_title)

        self.search_title_input = QLineEdit()
        self.search_title_input.setPlaceholderText("Title contains…")
        self.search_author_input = QLineEdit()
        self.search_author_input.setPlaceholderText("Author contains…")
        self.search_genre_input = QLineEdit()
        self.search_genre_input.setPlaceholderText("Genre contains…")
        filters_layout.addWidget(QLabel("Title"))
        filters_layout.addWidget(self.search_title_input)
        filters_layout.addWidget(QLabel("Author"))
        filters_layout.addWidget(self.search_author_input)
        filters_layout.addWidget(QLabel("Genre"))
        filters_layout.addWidget(self.search_genre_input)

        self.availability_filter = QComboBox()
        self.availability_filter.addItem("All availability", "all")
        self.availability_filter.addItem("Available now", "available")
        self.availability_filter.addItem("Out of stock", "unavailable")
        self.branch_filter = QComboBox()
        self.branch_filter.addItem("All branches", "all")
        self.branch_filter.addItem("Central Branch", "Central Branch")
        self.branch_filter.addItem("North Library", "North Library")
        self.branch_filter.addItem("Tech Hub Branch", "Tech Hub Branch")
        self.min_available_filter = QSpinBox()
        self.min_available_filter.setRange(0, 999)
        self.min_available_filter.setPrefix("Min available: ")
        self.catalog_sort_filter = QComboBox()
        self.catalog_sort_filter.addItem("Sort: Title A-Z", "title")
        self.catalog_sort_filter.addItem("Sort: Author A-Z", "author")
        self.catalog_sort_filter.addItem("Sort: Most available", "available")
        self.catalog_sort_filter.addItem("Sort: Largest collection", "total")
        self.clear_catalog_filters_btn = QPushButton("Clear Filters")
        self.clear_catalog_filters_btn.setObjectName("secondaryButton")
        filters_layout.addWidget(QLabel("Availability"))
        filters_layout.addWidget(self.availability_filter)
        filters_layout.addWidget(QLabel("Branch"))
        filters_layout.addWidget(self.branch_filter)
        filters_layout.addWidget(self.min_available_filter)
        filters_layout.addWidget(self.catalog_sort_filter)
        filters_layout.addStretch()
        filters_layout.addWidget(self.clear_catalog_filters_btn)
        catalog_body.addWidget(self.filter_drawer)

        catalog_main = QVBoxLayout()
        catalog_toolbar = QHBoxLayout()
        self.filter_toggle_btn = QPushButton("Hide filters")
        self.filter_toggle_btn.setObjectName("secondaryButton")
        self.search_btn = QPushButton("Apply filters")
        self.refresh_btn = QPushButton("Refresh catalog")
        catalog_toolbar.addWidget(self.filter_toggle_btn)
        catalog_toolbar.addStretch()
        catalog_toolbar.addWidget(self.search_btn)
        catalog_toolbar.addWidget(self.refresh_btn)
        catalog_main.addLayout(catalog_toolbar)
        self.catalog_scroll = QScrollArea()
        self.catalog_scroll.setObjectName("catalogScroll")
        self.catalog_scroll.setWidgetResizable(True)
        self.catalog_cards_widget = QWidget()
        self.catalog_cards_layout = QGridLayout(self.catalog_cards_widget)
        self.catalog_cards_layout.setContentsMargins(2, 2, 2, 2)
        self.catalog_cards_layout.setHorizontalSpacing(16)
        self.catalog_cards_layout.setVerticalSpacing(16)
        self.catalog_scroll.setWidget(self.catalog_cards_widget)
        catalog_main.addWidget(self.catalog_scroll, stretch=1)
        pagination = QHBoxLayout()
        self.catalog_page_label = QLabel("Page 1")
        self.catalog_page_label.setObjectName("mutedLabel")
        self.catalog_previous_btn = QPushButton("Previous")
        self.catalog_previous_btn.setObjectName("secondaryButton")
        self.catalog_next_btn = QPushButton("Next")
        self.catalog_next_btn.setObjectName("secondaryButton")
        pagination.addStretch()
        pagination.addWidget(self.catalog_previous_btn)
        pagination.addWidget(self.catalog_page_label)
        pagination.addWidget(self.catalog_next_btn)
        catalog_main.addLayout(pagination)
        catalog_body.addLayout(catalog_main, stretch=1)
        layout.addLayout(catalog_body, stretch=1)

        actions = QHBoxLayout()
        self.add_book_btn = QPushButton("Add Book")
        self.edit_book_btn = QPushButton("Edit Book")
        self.edit_book_btn.setObjectName("secondaryButton")
        self.delete_book_btn = QPushButton("Delete Book")
        self.delete_book_btn.setObjectName("dangerButton")
        actions.addWidget(self.add_book_btn)
        actions.addWidget(self.edit_book_btn)
        actions.addWidget(self.delete_book_btn)
        actions.addStretch()
        layout.addLayout(actions)
        self.pages.addWidget(page)

    def _build_loans_page(self) -> None:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(14)

        loans_group = QGroupBox("Loans")
        loans_layout = QVBoxLayout(loans_group)
        self.loans_intro_label = QLabel("Active and historical loans.")
        self.loans_intro_label.setObjectName("mutedLabel")

        loan_filters = QHBoxLayout()
        self.loan_status_filter = QComboBox()
        self.loan_status_filter.addItem("All loans", "all")
        self.loan_status_filter.addItem("Active only", "active")
        self.loan_status_filter.addItem("Returned only", "returned")
        self.loan_search_input = QLineEdit()
        self.loan_search_input.setPlaceholderText("Filter by book or user")
        loan_filters.addWidget(self.loan_status_filter)
        loan_filters.addWidget(self.loan_search_input)
        loan_filters.addStretch()

        self.loans_summary_label = QLabel("0 loans")
        self.loans_summary_label.setObjectName("countPill")
        loan_filters.addWidget(self.loans_summary_label)

        self.loans_table = QTableWidget(0, 7)
        self.loans_table.setAlternatingRowColors(True)
        self.loans_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.loans_table.horizontalHeader().setSectionResizeMode(
            6, QHeaderView.ResizeMode.ResizeToContents
        )
        self.loans_table.verticalHeader().setVisible(False)
        loans_layout.addWidget(self.loans_intro_label)
        loans_layout.addLayout(loan_filters)
        loans_layout.addWidget(self.loans_table)
        layout.addWidget(loans_group)

        footer = QHBoxLayout()
        self.loans_refresh_btn = QPushButton("Refresh Loans")
        self.loans_refresh_btn.setObjectName("secondaryButton")
        footer.addWidget(self.loans_refresh_btn)
        footer.addStretch()
        layout.addLayout(footer)
        self.pages.addWidget(page)

    def set_presenter(self, presenter: object) -> None:
        self.presenter = presenter

    def show_page(self, index: int) -> None:
        self.pages.setCurrentIndex(index)
        titles = {
            0: ("Dashboard", "Library overview and activity"),
            1: ("Catalog", "Search and browse the book collection"),
            2: ("Loans", "Borrowing activity and returns"),
        }
        title, subtitle = titles.get(index, titles[0])
        self.page_title_label.setText(title)
        self.page_subtitle_label.setText(subtitle)

    @Slot()
    def on_dashboard_nav_clicked(self) -> None:
        self.show_page(0)
        if self.presenter:
            self.presenter.handle_open_dashboard_tab()

    @Slot()
    def on_catalog_nav_clicked(self) -> None:
        self.show_page(1)
        if self.presenter:
            self.presenter.handle_open_catalog_tab()

    @Slot()
    def on_theme_toggle_clicked(self) -> None:
        if self.presenter:
            self.presenter.handle_theme_toggle()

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
    def on_add_book_clicked(self) -> None:
        if self.presenter:
            self.presenter.handle_open_create_dialog()

    @Slot()
    def on_edit_book_clicked(self) -> None:
        if self.presenter:
            self.presenter.handle_open_edit_dialog()

    def get_selected_book(self) -> dict[str, object] | None:
        book_id = self._selected_book_id
        if not book_id:
            return None
        for book in self._all_books:
            if str(book.get("id", "")) == book_id:
                return book
        for book in self._filtered_books:
            if str(book.get("id", "")) == book_id:
                return book
        return None

    @Slot()
    def on_delete_book_clicked(self) -> None:
        if self.presenter:
            self.presenter.handle_delete_book()

    @Slot()
    def on_loans_nav_clicked(self) -> None:
        self.show_page(2)
        if self.presenter:
            self.presenter.handle_open_loans_tab()

    @Slot()
    def on_refresh_loans_clicked(self) -> None:
        if self.presenter:
            self.presenter.handle_refresh_loans()

    @Slot()
    def on_logout_clicked(self) -> None:
        if self.presenter:
            self.presenter.handle_logout()

    @Slot()
    def on_clear_catalog_filters_clicked(self) -> None:
        self.search_title_input.clear()
        self.search_author_input.clear()
        self.search_genre_input.clear()
        self.availability_filter.setCurrentIndex(0)
        if self._current_role == "Librarian" and self._librarian_branch_name:
            locked_index = self.branch_filter.findData(self._librarian_branch_name)
            self.branch_filter.setCurrentIndex(locked_index if locked_index >= 0 else 0)
        else:
            self.branch_filter.setCurrentIndex(0)
        self.min_available_filter.setValue(0)
        self.catalog_sort_filter.setCurrentIndex(0)
        if self.presenter:
            self.presenter.handle_refresh()
        else:
            self._apply_catalog_filters()

    @Slot()
    def on_filter_toggle_clicked(self) -> None:
        drawer_is_visible = self.filter_drawer.isVisible()
        self.filter_drawer.setVisible(not drawer_is_visible)
        self.filter_toggle_btn.setText("Show filters" if drawer_is_visible else "Hide filters")

    @Slot()
    def on_catalog_previous_clicked(self) -> None:
        if self.presenter:
            self.presenter.handle_catalog_page(self._catalog_offset - self._catalog_limit)

    @Slot()
    def on_catalog_next_clicked(self) -> None:
        if self.presenter:
            self.presenter.handle_catalog_page(self._catalog_offset + self._catalog_limit)

    def _schedule_catalog_filter(self, *_args: object) -> None:
        self._catalog_filter_timer.start()

    @Slot()
    def on_ai_assistant_clicked(self) -> None:
        if self.presenter:
            self.presenter.handle_open_ai_assistant()

    def _select_book_card(self, book_id: str) -> None:
        self._selected_book_id = book_id
        for card_id, card in self._book_cards.items():
            card.setProperty("selected", card_id == book_id)
            card.style().unpolish(card)
            card.style().polish(card)
        if book_id:
            self.set_status(f"Selected book ready for Edit / Delete.")

    def _make_selectable_card(self, book_id: str) -> QFrame:
        card = _SelectableBookCard(book_id)
        card.selected.connect(self._select_book_card)
        return card

    def _open_book_details(self, book_id: str) -> None:
        if book_id and self.presenter:
            self.presenter.handle_book_details(book_id)

    def _on_borrow_clicked(self, book_id: str) -> None:
        if self.presenter:
            self.presenter.handle_borrow(book_id)

    def _on_wishlist_clicked(self, book_id: str) -> None:
        if self.presenter:
            self.presenter.handle_wishlist_toggle(book_id)


    def get_selected_book_id(self) -> str | None:
        return self._selected_book_id

    def set_user_info(
        self,
        username: str,
        role: str,
        branch_name: str | None = None,
        branch_id: str | None = None,
    ) -> None:
        self._current_role = role
        self._librarian_branch_id = branch_id if role == "Librarian" else None
        self._librarian_branch_name = branch_name if role == "Librarian" else None
        if role == "Librarian" and branch_name:
            self.user_info_label.setText(f"Signed in as {username} ({role} · {branch_name})")
        else:
            self.user_info_label.setText(f"Signed in as {username} ({role})")
        is_librarian = role == "Librarian"
        is_reader = role == "Reader"
        for button in (self.add_book_btn, self.edit_book_btn, self.delete_book_btn):
            button.setVisible(is_librarian)
            button.setEnabled(is_librarian)
        self._catalog_borrow_visible = is_librarian
        self._catalog_wishlist_visible = is_reader
        self.recommendations_group.setVisible(is_reader)
        self.reading_goal_group.setVisible(is_reader)
        if is_librarian and self._librarian_branch_name:
            # Lock catalog branch filter to the staff member's branch.
            locked_index = self.branch_filter.findData(self._librarian_branch_name)
            if locked_index >= 0:
                self.branch_filter.setCurrentIndex(locked_index)
            self.branch_filter.setEnabled(False)
        else:
            self.branch_filter.setEnabled(True)
        self.loans_intro_label.setText(
            "All active and historical loans. Staff assign and return books at the branch."
            if is_librarian
            else "Your loans including past returns. Use Returned only to view reading history."
        )
        self.loans_table.setHorizontalHeaderLabels(
            ["Book", "User", "Borrowed At", "Due / Remaining", "Returned At", "Status", "Actions"]
            if is_librarian
            else ["Book", "Borrower", "Borrowed At", "Due / Remaining", "Returned At", "Status", "Actions"]
        )
        if is_reader:
            self._stat_captions["primary"].setText("Books Read This Year")
            self._stat_captions["secondary"].setText("Active Loans")
            self._stat_captions["tertiary"].setText("Days to Nearest Due")
            self._stat_captions["quaternary"].setText("Favorite Genre")
        else:
            self._stat_captions["primary"].setText("Total Books")
            self._stat_captions["secondary"].setText("Available Copies")
            self._stat_captions["tertiary"].setText("Active Loans")
            self._stat_captions["quaternary"].setText("Users")

    def set_theme_button_label(self, dark_mode: bool) -> None:
        self.theme_toggle_btn.setText("Light Theme" if dark_mode else "Dark Theme")

    def set_status(self, message: str) -> None:
        self.status_bar.showMessage(message)

    def display_books(
        self,
        books_list: list[dict[str, object]],
        cover_pixmaps: dict[str, QPixmap] | None = None,
        total: int | None = None,
        offset: int = 0,
        limit: int = 24,
        *,
        preserve_selection: bool = False,
    ) -> None:
        selected_id = self._selected_book_id if preserve_selection else None
        self._all_books = books_list
        if cover_pixmaps:
            self._cover_pixmaps.update(cover_pixmaps)
        self._catalog_total = total if total is not None else len(books_list)
        self._catalog_offset = offset
        self._catalog_limit = limit
        self._row_book_ids.clear()
        if not preserve_selection:
            self._selected_book_id = None
        page_number = (offset // max(limit, 1)) + 1
        page_count = max(1, (self._catalog_total + max(limit, 1) - 1) // max(limit, 1))
        self.catalog_page_label.setText(f"Page {page_number} of {page_count}")
        self.catalog_previous_btn.setEnabled(offset > 0)
        self.catalog_next_btn.setEnabled(offset + limit < self._catalog_total)
        self._apply_catalog_filters()
        if selected_id:
            self._select_book_card(selected_id)

    def refresh_catalog_cards(self) -> None:
        """Re-render catalog from current in-memory books without clearing selection."""
        selected_id = self._selected_book_id
        self._apply_catalog_filters()
        if selected_id:
            self._select_book_card(selected_id)

    def set_catalog_borrow_enabled(self, enabled: bool) -> None:
        if self._catalog_borrow_visible == enabled:
            return
        self._catalog_borrow_visible = enabled
        if self._all_books:
            self._render_catalog_cards()

    def set_wishlist_ids(self, book_ids: list[str] | set[str]) -> None:
        self._wishlist_ids = {str(item) for item in book_ids}
        if self._all_books:
            self._render_catalog_cards()

    def display_loans(self, loans_list: list[dict[str, object]], role: str) -> None:
        self._current_role = role
        self._all_loans = loans_list
        self._apply_loan_filters()

    def _apply_catalog_filters(self, *_args: object) -> None:
        title_query = self.search_title_input.text().strip().lower()
        author_query = self.search_author_input.text().strip().lower()
        genre_query = self.search_genre_input.text().strip().lower()
        availability = self.availability_filter.currentData()
        branch_filter = self.branch_filter.currentData()
        min_available = self.min_available_filter.value()

        filtered: list[dict[str, object]] = []
        for book in self._all_books:
            title = str(book.get("title", "")).lower()
            author = str(book.get("author", "")).lower()
            genre = str(book.get("genre", "")).lower()
            available, _total = self._card_stock_counts(book)
            if title_query and title_query not in title:
                continue
            if author_query and author_query not in author:
                continue
            if genre_query and genre_query not in genre:
                continue
            if availability == "available" and available <= 0:
                continue
            if availability == "unavailable" and available > 0:
                continue
            if available < min_available:
                continue
            if branch_filter and branch_filter != "all":
                branch_stock = book.get("branch_stock")
                if not isinstance(branch_stock, list):
                    continue
                has_branch = False
                for item in branch_stock:
                    if not isinstance(item, dict):
                        continue
                    if str(item.get("branch_name", "")) != str(branch_filter):
                        continue
                    if int(item.get("available_copies", 0) or 0) > 0 or int(
                        item.get("total_copies", 0) or 0
                    ) > 0:
                        has_branch = True
                        break
                if not has_branch:
                    continue
            filtered.append(book)

        sort_key = self.catalog_sort_filter.currentData()
        if sort_key == "author":
            filtered.sort(key=lambda item: str(item.get("author", "")).lower())
        elif sort_key == "available":
            filtered.sort(key=lambda item: int(item.get("available", 0) or 0), reverse=True)
        elif sort_key == "total":
            filtered.sort(key=lambda item: int(item.get("total_copies", 0) or 0), reverse=True)
        else:
            filtered.sort(key=lambda item: str(item.get("title", "")).lower())

        self._filtered_books = filtered
        self.catalog_count_label.setText(
            f"{len(filtered)} shown of {self._catalog_total} books"
        )
        self._render_catalog_cards()

    def _render_catalog_cards(self) -> None:
        while self.catalog_cards_layout.count():
            item = self.catalog_cards_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

        self._book_cards.clear()
        self._cover_labels.clear()
        self._cover_queue.clear()
        if not self._filtered_books:
            empty = QLabel("No books match these filters.")
            empty.setObjectName("emptyState")
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.catalog_cards_layout.addWidget(empty, 0, 0)
            return

        columns = max(1, self.catalog_scroll.viewport().width() // 340)
        for index, book in enumerate(self._filtered_books):
            card = self._make_book_card(book)
            row = index // columns
            column = index % columns
            self.catalog_cards_layout.addWidget(card, row, column)
        self.catalog_cards_layout.setRowStretch((len(self._filtered_books) // columns) + 1, 1)

    def _make_book_card(self, book: dict[str, object]) -> QFrame:
        book_id = str(book.get("id", ""))
        available, total = self._card_stock_counts(book)

        card = self._make_selectable_card(book_id)
        card.setObjectName("bookCard")
        card.setProperty("selected", book_id == self._selected_book_id)
        card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        card.setMinimumHeight(260)
        card.setCursor(Qt.CursorShape.PointingHandCursor)
        self._book_cards[book_id] = card

        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(10)

        top = QHBoxLayout()
        cover = QLabel()
        cover.setObjectName("coverPlaceholder")
        cover.setFixedSize(QSize(96, 132))
        cover.setAlignment(Qt.AlignmentFlag.AlignCenter)
        cover_url = book.get("cover_image_url")
        cover_pixmap = self._cover_pixmaps.get(book_id)
        if cover_pixmap is not None:
            cover.setPixmap(
                cover_pixmap.scaled(
                    cover.size(),
                    Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                    Qt.TransformationMode.SmoothTransformation,
                )
            )
        else:
            fallback_cover = self._make_cover_art(
                str(book.get("title", "")),
                str(book.get("genre", "")),
                isinstance(cover_url, str) and bool(cover_url.strip()),
            )
            cover.setPixmap(fallback_cover)
            if isinstance(cover_url, str) and cover_url.strip():
                self._load_cover_image(cover_url, cover)
        top.addWidget(cover)

        info = QVBoxLayout()
        title = QLabel(str(book.get("title", "")) or "Untitled")
        title.setObjectName("bookTitle")
        title.setWordWrap(True)
        author = QLabel(f"by {book.get('author', '')}")
        author.setObjectName("mutedLabel")
        genre = QLabel(str(book.get("genre", "")))
        genre.setObjectName("genreBadge")
        isbn = QLabel(f"ISBN {book.get('isbn', '')}")
        isbn.setObjectName("mutedLabel")
        info.addWidget(title)
        info.addWidget(author)
        info.addWidget(genre)
        info.addWidget(isbn)
        info.addStretch()
        top.addLayout(info, stretch=1)
        layout.addLayout(top)

        if self._current_role == "Librarian" and self._librarian_branch_name:
            availability = QLabel(
                f"{self._librarian_branch_name}: {available} available / {total} total"
            )
        else:
            availability = QLabel(f"{available} available / {total} total")
        availability.setObjectName("availableBadge" if available > 0 else "unavailableBadge")
        layout.addWidget(availability)

        badges_row = QHBoxLayout()
        badges_row.setSpacing(8)
        for object_name, text in self._book_feature_badges(book):
            badge = QLabel(text)
            badge.setObjectName(object_name)
            badges_row.addWidget(badge)
        badges_row.addStretch()
        layout.addLayout(badges_row)

        # Readers see multi-branch availability; librarians only see their own branch above.
        if self._current_role != "Librarian":
            branch_stock = book.get("branch_stock")
            if isinstance(branch_stock, list) and branch_stock:
                branch_bits: list[str] = []
                for item in branch_stock:
                    if not isinstance(item, dict):
                        continue
                    name = str(item.get("branch_name", "")).strip()
                    if not name:
                        continue
                    qty = int(item.get("available_copies", 0) or 0)
                    branch_bits.append(f"{name}: {qty} available")
                if branch_bits:
                    branches_label = QLabel(", ".join(branch_bits))
                    branches_label.setObjectName("mutedLabel")
                    branches_label.setWordWrap(True)
                    layout.addWidget(branches_label)
                else:
                    empty_branches = QLabel("No branch stock recorded.")
                    empty_branches.setObjectName("mutedLabel")
                    layout.addWidget(empty_branches)
            else:
                empty_branches = QLabel("No branch stock recorded.")
                empty_branches.setObjectName("mutedLabel")
                layout.addWidget(empty_branches)

        actions = QHBoxLayout()
        select_btn = QPushButton("Select")
        select_btn.setObjectName("secondaryButton")
        details_btn = QPushButton("Details")
        details_btn.setObjectName("secondaryButton")
        select_btn.clicked.connect(lambda _checked=False, bid=book_id: self._select_book_card(bid))
        details_btn.clicked.connect(lambda _checked=False, bid=book_id: self._open_book_details(bid))
        actions.addWidget(select_btn)
        actions.addWidget(details_btn)

        if self._catalog_wishlist_visible:
            wishlisted = book_id in self._wishlist_ids or bool(book.get("wishlisted"))
            wishlist_btn = QPushButton("★ Saved" if wishlisted else "☆ Wishlist")
            wishlist_btn.setObjectName("secondaryButton")
            wishlist_btn.clicked.connect(
                lambda _checked=False, bid=book_id: self._on_wishlist_clicked(bid)
            )
            actions.addWidget(wishlist_btn)

        if self._catalog_borrow_visible:
            borrow_btn = QPushButton("Assign")
            borrow_btn.setEnabled(available > 0)
            borrow_btn.clicked.connect(
                lambda _checked=False, bid=book_id: self._on_borrow_clicked(bid)
            )
            actions.addWidget(borrow_btn)

        layout.addLayout(actions)
        return card

    def _card_stock_counts(self, book: dict[str, object]) -> tuple[int, int]:
        """Return available/total for card display; librarians are scoped to their branch."""
        available = int(book.get("available", 0) or 0)
        total = int(book.get("total_copies", 0) or 0)
        if self._current_role != "Librarian":
            return available, total

        branch_stock = book.get("branch_stock")
        if not isinstance(branch_stock, list):
            return 0, 0

        for item in branch_stock:
            if not isinstance(item, dict):
                continue
            item_branch_id = str(item.get("branch_id", ""))
            item_branch_name = str(item.get("branch_name", ""))
            matches_id = bool(self._librarian_branch_id) and item_branch_id == self._librarian_branch_id
            matches_name = (
                bool(self._librarian_branch_name) and item_branch_name == self._librarian_branch_name
            )
            if matches_id or matches_name:
                return (
                    int(item.get("available_copies", 0) or 0),
                    int(item.get("total_copies", 0) or 0),
                )
        return 0, 0

    def _book_feature_badges(self, book: dict[str, object]) -> list[tuple[str, str]]:
        badges: list[tuple[str, str]] = []
        available, total = self._card_stock_counts(book)
        title = str(book.get("title", ""))

        trending = (0 < available <= 2 and total >= 4) or (
            bool(title) and (sum(ord(ch) for ch in title) % 7 == 0) and available > 0
        )
        if trending:
            badges.append(("trendingBadge", "🔥 Trending"))

        if self._current_role == "Librarian":
            if self._librarian_branch_name and available >= 3:
                badges.append(("popularBadge", f"Popular in {self._librarian_branch_name}"))
            return badges[:2]

        branch_stock = book.get("branch_stock")
        popular_branch: str | None = None
        max_branch_available = 0
        if isinstance(branch_stock, list):
            for item in branch_stock:
                if not isinstance(item, dict):
                    continue
                qty = int(item.get("available_copies", 0) or 0)
                if qty > max_branch_available:
                    max_branch_available = qty
                    popular_branch = str(item.get("branch_name", "")) or None
        if popular_branch and max_branch_available >= 3:
            badges.append(("popularBadge", f"Popular in {popular_branch}"))
        return badges[:2]

    @staticmethod
    def _make_cover_art(title: str, genre: str, has_external_cover: bool) -> QPixmap:
        pixmap = QPixmap(96, 132)
        palette = ("#2563eb", "#7c3aed") if has_external_cover else ("#475569", "#1e293b")
        pixmap.fill(QColor(palette[0]))
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(QRect(0, 0, 96, 132), QColor(palette[1]))
        painter.setPen(QColor("#ffffff"))
        painter.drawText(
            QRect(10, 18, 76, 70),
            Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap,
            title[:42] or "Book",
        )
        painter.setPen(QColor("#dbeafe"))
        painter.drawText(
            QRect(10, 96, 76, 24),
            Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap,
            genre[:18] or "Library",
        )
        painter.end()
        return pixmap

    def _load_cover_image(self, cover_url: str, cover_label: QLabel) -> None:
        cached_cover = self._cover_pixmaps.get(cover_url)
        if cached_cover is not None:
            cover_label.setPixmap(
                cached_cover.scaled(
                    cover_label.size(),
                    Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                    Qt.TransformationMode.SmoothTransformation,
                )
            )
            return
        if cover_url in self._cover_failures:
            return
        self._cover_labels.setdefault(cover_url, []).append(cover_label)
        if cover_url not in self._cover_inflight and cover_url not in self._cover_queue:
            self._cover_queue.append(cover_url)
            self._start_queued_cover_requests()

    def _start_queued_cover_requests(self) -> None:
        while (
            self._cover_queue
            and len(self._cover_inflight) < self._cover_concurrency_limit
        ):
            cover_url = self._cover_queue.pop(0)
            if cover_url in self._cover_inflight:
                continue
            self._cover_inflight.add(cover_url)
            request = QNetworkRequest(QUrl(cover_url))
            reply = self._cover_manager.get(request)
            reply.finished.connect(
                lambda url=cover_url, item=reply: self._on_cover_loaded(url, item)
            )

    def _on_cover_loaded(self, cover_url: str, reply: QNetworkReply) -> None:
        try:
            if reply.error() != QNetworkReply.NetworkError.NoError:
                self._cover_failures.add(cover_url)
                return
            pixmap = QPixmap()
            if not pixmap.loadFromData(bytes(reply.readAll())):
                self._cover_failures.add(cover_url)
                return
            self._cover_pixmaps[cover_url] = pixmap
            for cover_label in self._cover_labels.pop(cover_url, []):
                cover_label.setPixmap(
                    pixmap.scaled(
                        cover_label.size(),
                        Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                        Qt.TransformationMode.SmoothTransformation,
                    )
                )
        finally:
            self._cover_inflight.discard(cover_url)
            reply.deleteLater()
            self._start_queued_cover_requests()

    def _apply_loan_filters(self, *_args: object) -> None:
        status = self.loan_status_filter.currentData()
        query = self.loan_search_input.text().strip().lower()
        filtered: list[dict[str, object]] = []
        for loan in self._all_loans:
            is_active = bool(loan.get("is_active"))
            if status == "active" and not is_active:
                continue
            if status == "returned" and is_active:
                continue
            haystack = " ".join(
                (
                    str(loan.get("book_title", "")),
                    str(loan.get("username", "")),
                )
            ).lower()
            if query and query not in haystack:
                continue
            filtered.append(loan)
        self._render_loans(filtered)

    def _render_loans(self, loans_list: list[dict[str, object]]) -> None:
        self.loans_table.setRowCount(0)
        is_librarian = self._current_role == "Librarian"
        active_count = sum(1 for loan in loans_list if loan.get("is_active"))
        returned_count = len(loans_list) - active_count
        self.loans_summary_label.setText(
            f"{len(loans_list)} shown | {active_count} active | {returned_count} returned"
        )
        for row_idx, loan in enumerate(loans_list):
            self.loans_table.insertRow(row_idx)
            is_active = bool(loan.get("is_active"))
            is_overdue = bool(loan.get("is_overdue"))
            status_label = "Returned" if not is_active else str(
                loan.get("status_label") or "Active"
            )
            due_text = str(loan.get("due_date") or "-")
            if is_active and loan.get("days_remaining") is not None:
                days = int(loan.get("days_remaining") or 0)
                if is_overdue:
                    due_text = f"OVERDUE ({abs(days)}d)"
                else:
                    due_text = f"{days} day(s) left"
            elif not is_active:
                due_text = str(loan.get("due_date") or "-")

            returned_at = str(loan.get("returned_at") or "-") if not is_active else "-"

            values = [
                str(loan.get("book_title", "")),
                str(loan.get("username", "")) if is_librarian else str(loan.get("username", "Me")),
                str(loan.get("borrowed_at", "")),
                due_text,
                returned_at,
                status_label,
            ]
            for col, value in enumerate(values):
                item = QTableWidgetItem(value)
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                if col in {3, 5} and is_overdue and is_active:
                    item.setForeground(QColor("#dc2626"))
                elif col == 3 and is_active and not is_overdue:
                    item.setForeground(QColor("#16a34a"))
                elif col == 5 and not is_active:
                    item.setForeground(QColor("#64748b"))
                self.loans_table.setItem(row_idx, col, item)

            if is_active and is_librarian:
                return_btn = QPushButton("Return")
                return_btn.clicked.connect(
                    lambda _checked=False, loan_id=str(loan.get("id", "")): self._on_return_clicked(
                        loan_id
                    )
                )
                self.loans_table.setCellWidget(row_idx, 6, return_btn)
            elif is_active and is_overdue:
                overdue_label = QLabel("OVERDUE - Please Return to Branch")
                overdue_label.setObjectName("overdueBadge")
                overdue_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
                overdue_label.setWordWrap(True)
                self.loans_table.setCellWidget(row_idx, 6, overdue_label)
            elif is_active:
                waiting = QLabel("At branch")
                waiting.setObjectName("dueSoonBadge")
                waiting.setAlignment(Qt.AlignmentFlag.AlignCenter)
                self.loans_table.setCellWidget(row_idx, 6, waiting)
            else:
                returned_label = QLabel("Returned")
                returned_label.setObjectName("returnedBadge")
                returned_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
                self.loans_table.setCellWidget(row_idx, 6, returned_label)

    def _on_return_clicked(self, loan_id: str) -> None:
        if self.presenter:
            self.presenter.handle_return(loan_id)

    def set_dashboard_loading(self, loading: bool) -> None:
        self.dashboard_loading_label.setVisible(loading)
        self.dashboard_loading_bar.setVisible(loading)
        if loading:
            self.dashboard_loading_label.setText("Loading dashboard data…")
            for key in ("primary", "secondary", "tertiary", "quaternary"):
                if self.stat_cards[key].text() in {"0", "—", ""}:
                    self.stat_cards[key].setText("…")
            if self.genre_chart_layout.count() == 0:
                placeholder = QLabel("Loading charts…")
                placeholder.setObjectName("mutedLabel")
                placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
                self.genre_chart_layout.addWidget(placeholder)
            if self.status_chart_layout.count() == 0:
                placeholder = QLabel("Loading charts…")
                placeholder.setObjectName("mutedLabel")
                placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
                self.status_chart_layout.addWidget(placeholder)

    def apply_dashboard_bootstrap(self, stats: dict[str, object], role: str) -> None:
        """Paint immediate values from local catalog cache while the full dashboard loads."""
        if role == "Librarian":
            if "total_books" in stats:
                self.stat_cards["primary"].setText(str(stats.get("total_books", "…")))
            if "available_copies" in stats:
                self.stat_cards["secondary"].setText(str(stats.get("available_copies", "…")))
            self.stat_cards["tertiary"].setText(str(stats.get("active_loans", "…")))
            self.stat_cards["quaternary"].setText(str(stats.get("registered_users", "…")))
        self.set_dashboard_loading(True)

    def display_dashboard(self, stats: dict[str, object], role: str) -> None:
        self.set_dashboard_loading(False)
        if role == "Librarian":
            self.stat_cards["primary"].setText(str(stats.get("total_books", 0)))
            self.stat_cards["secondary"].setText(str(stats.get("available_copies", 0)))
            self.stat_cards["tertiary"].setText(str(stats.get("active_loans", 0)))
            self.stat_cards["quaternary"].setText(str(stats.get("registered_users", 0)))
            genre_data = stats.get("genre_distribution", [])
            status_data = stats.get("availability_distribution", [])
            self.recommendations_group.setVisible(False)
            self.reading_goal_group.setVisible(False)
        else:
            nearest = stats.get("days_until_nearest_due")
            nearest_text = "-" if nearest is None else str(nearest)
            books_read = int(stats.get("books_read_this_year", 0) or 0)
            reading_goal = int(stats.get("reading_goal", 12) or 12)
            progress = stats.get("reading_goal_progress")
            if progress is None:
                progress = min(100.0, (books_read / max(reading_goal, 1)) * 100.0)
            self.stat_cards["primary"].setText(str(books_read))
            self.stat_cards["secondary"].setText(str(stats.get("active_loans", 0)))
            self.stat_cards["tertiary"].setText(nearest_text)
            self.stat_cards["quaternary"].setText(str(stats.get("favorite_genre") or "-"))
            genre_data = stats.get("genre_distribution", [])
            status_data = stats.get("loan_status_distribution", [])
            self.recommendations_group.setVisible(True)
            self.reading_goal_group.setVisible(True)
            self.reading_goal_label.setText(
                f"{books_read} / {reading_goal} books this year"
            )
            self.reading_goal_bar.setValue(int(float(progress)))
            self._render_recommendations(stats.get("recommendations", []))
        self._replace_chart(self.genre_chart_layout, self._make_pie_chart(genre_data))
        self._replace_chart(self.status_chart_layout, self._make_bar_chart(status_data))

    def _render_recommendations(self, books: object) -> None:
        while self.recommendations_row.count():
            item = self.recommendations_row.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        items = books if isinstance(books, list) else []
        if not items:
            empty = QLabel("Browse the catalog to build personalized recommendations.")
            empty.setObjectName("mutedLabel")
            self.recommendations_row.addWidget(empty)
            self.recommendations_row.addStretch()
            return
        for book in items[:5]:
            if not isinstance(book, dict):
                continue
            chip = _ClickableBookCard()
            chip.setObjectName("recommendationCard")
            chip.setCursor(Qt.CursorShape.PointingHandCursor)
            chip.setToolTip("Open book details")
            chip_layout = QVBoxLayout(chip)
            chip_layout.setContentsMargins(10, 8, 10, 8)
            chip_layout.setSpacing(2)
            title = QLabel(str(book.get("title", "Untitled")))
            title.setObjectName("recommendationTitle")
            title.setWordWrap(True)
            author = QLabel(str(book.get("author", "")))
            author.setObjectName("mutedLabel")
            chip_layout.addWidget(title)
            chip_layout.addWidget(author)
            chip.setFixedSize(148, 78)
            chip.clicked.connect(
                lambda payload=book: self._on_recommendation_clicked(payload)
            )
            self.recommendations_row.addWidget(chip)
        self.recommendations_row.addStretch()

    def _on_recommendation_clicked(self, book: dict[str, object]) -> None:
        if self.presenter:
            self.presenter.handle_recommendation_open(book)

    @staticmethod
    def _chart_font(point_size: int = 10) -> QFont:
        size = point_size if point_size > 0 else 10
        font = QFont("Segoe UI", size)
        if font.pointSize() <= 0:
            font.setPointSize(size)
        return font

    @staticmethod
    def _replace_chart(layout: QVBoxLayout, chart_view: QChartView) -> None:
        while layout.count():
            item = layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        layout.addWidget(chart_view)

    @staticmethod
    def _make_pie_chart(items: object) -> QChartView:
        series = QPieSeries()
        if isinstance(items, list):
            for item in items:
                if isinstance(item, dict):
                    series.append(str(item.get("label", "")), int(item.get("value", 0)))
        if series.count() == 0:
            series.append("No data", 1)
        chart = QChart()
        chart.addSeries(series)
        chart.setFont(BookLibraryView._chart_font(10))
        legend = chart.legend()
        legend.setAlignment(Qt.AlignmentFlag.AlignBottom)
        legend.setFont(BookLibraryView._chart_font(9))
        chart.setBackgroundVisible(False)
        view = QChartView(chart)
        view.setRenderHint(QPainter.RenderHint.Antialiasing)
        return view

    @staticmethod
    def _make_bar_chart(items: object) -> QChartView:
        labels: list[str] = []
        values: list[int] = []
        if isinstance(items, list):
            for item in items:
                if isinstance(item, dict):
                    labels.append(str(item.get("label", "")))
                    values.append(int(item.get("value", 0)))
        if not labels:
            labels = ["No data"]
            values = [0]
        bar_set = QBarSet("Count")
        bar_set.append(values)
        series = QBarSeries()
        series.append(bar_set)
        chart = QChart()
        chart.addSeries(series)
        chart.setFont(BookLibraryView._chart_font(10))
        axis_x = QBarCategoryAxis()
        axis_x.append(labels)
        axis_x.setLabelsFont(BookLibraryView._chart_font(9))
        axis_y = QValueAxis()
        axis_y.setRange(0, max(values + [1]))
        axis_y.setLabelsFont(BookLibraryView._chart_font(9))
        chart.addAxis(axis_x, Qt.AlignmentFlag.AlignBottom)
        chart.addAxis(axis_y, Qt.AlignmentFlag.AlignLeft)
        series.attachAxis(axis_x)
        series.attachAxis(axis_y)
        chart.legend().setVisible(False)
        chart.setBackgroundVisible(False)
        view = QChartView(chart)
        view.setRenderHint(QPainter.RenderHint.Antialiasing)
        return view

    def prompt_customer_username(self) -> str | None:
        dialog = _AssignCustomerDialog(self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return None
        return dialog.username()

    def begin_assign_flow(self, on_submit: object) -> "_AssignCustomerDialog":
        """Open assign dialog; on_submit(username, dialog) runs when user confirms."""
        dialog = _AssignCustomerDialog(self)
        dialog.setModal(True)
        dialog.set_submit_handler(on_submit)
        dialog.open()
        dialog.raise_()
        dialog.activateWindow()
        return dialog
