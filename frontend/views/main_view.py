from PySide6.QtCore import QRect, QSize, Qt, QTimer, QUrl, Slot
from PySide6.QtGui import QColor, QPainter, QPixmap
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
        self._catalog_borrow_visible = True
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

        brand = QLabel("Smart Book\nHaven")
        brand.setObjectName("brandLabel")
        brand_icon = QLabel()
        brand_icon.setObjectName("brandIcon")
        brand_icon.setPixmap(logo_pixmap(48))
        brand_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        brand_box = QHBoxLayout()
        brand_box.setSpacing(10)
        brand_box.addWidget(brand_icon)
        brand_box.addWidget(brand)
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

        self.dashboard_nav_btn.clicked.connect(lambda: self.show_page(0))
        self.catalog_nav_btn.clicked.connect(lambda: self.show_page(1))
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
        if hasattr(self, "chat_fab"):
            margin = 28
            self.chat_fab.move(
                self._root.width() - self.chat_fab.width() - margin,
                self._root.height() - self.chat_fab.height() - margin,
            )
        if hasattr(self, "catalog_scroll") and self._filtered_books:
            self._catalog_resize_timer.start()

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
            value = QLabel("0")
            value.setObjectName("statValue")
            caption = QLabel(label)
            caption.setObjectName("mutedLabel")
            card_layout.addWidget(value)
            card_layout.addWidget(caption)
            self.stat_cards[key] = value
            cards.addWidget(card, 0, index)
        layout.addLayout(cards)

        chart_row = QHBoxLayout()
        self.genre_chart_container = QGroupBox("Genre Distribution")
        self.genre_chart_layout = QVBoxLayout(self.genre_chart_container)
        self.status_chart_container = QGroupBox("Availability / Activity")
        self.status_chart_layout = QVBoxLayout(self.status_chart_container)
        chart_row.addWidget(self.genre_chart_container)
        chart_row.addWidget(self.status_chart_container)
        layout.addLayout(chart_row, stretch=1)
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

        self.loans_table = QTableWidget(0, 5)
        self.loans_table.setAlternatingRowColors(True)
        self.loans_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.loans_table.horizontalHeader().setSectionResizeMode(
            4, QHeaderView.ResizeMode.ResizeToContents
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

    @Slot()
    def on_delete_book_clicked(self) -> None:
        if self.presenter:
            self.presenter.handle_delete_book()

    @Slot()
    def on_loans_nav_clicked(self) -> None:
        if self.presenter:
            self.presenter.handle_open_borrowed_books()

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

    def _open_book_details(self, book_id: str) -> None:
        if book_id and self.presenter:
            self.presenter.handle_book_details(book_id)

    def _on_borrow_clicked(self, book_id: str) -> None:
        if self.presenter:
            self.presenter.handle_borrow(book_id)


    def get_selected_book_id(self) -> str | None:
        return self._selected_book_id

    def set_user_info(self, username: str, role: str) -> None:
        self._current_role = role
        self.user_info_label.setText(f"Signed in as {username} ({role})")
        is_librarian = role == "Librarian"
        self.add_book_btn.setEnabled(is_librarian)
        self.edit_book_btn.setEnabled(is_librarian)
        self.delete_book_btn.setEnabled(is_librarian)
        self.loans_intro_label.setText(
            "All active and historical loans." if is_librarian else "Your personal loans only."
        )
        self.loans_table.setHorizontalHeaderLabels(
            ["Book", "User", "Borrowed At", "Status", "Actions"]
            if is_librarian
            else ["Book", "Borrower", "Borrowed At", "Status", "Actions"]
        )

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
    ) -> None:
        self._all_books = books_list
        if cover_pixmaps:
            self._cover_pixmaps.update(cover_pixmaps)
        self._catalog_total = total if total is not None else len(books_list)
        self._catalog_offset = offset
        self._catalog_limit = limit
        self._row_book_ids.clear()
        self._selected_book_id = None
        page_number = (offset // max(limit, 1)) + 1
        page_count = max(1, (self._catalog_total + max(limit, 1) - 1) // max(limit, 1))
        self.catalog_page_label.setText(f"Page {page_number} of {page_count}")
        self.catalog_previous_btn.setEnabled(offset > 0)
        self.catalog_next_btn.setEnabled(offset + limit < self._catalog_total)
        self._apply_catalog_filters()

    def set_catalog_borrow_enabled(self, enabled: bool) -> None:
        if self._catalog_borrow_visible == enabled:
            return
        self._catalog_borrow_visible = enabled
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
        min_available = self.min_available_filter.value()

        filtered: list[dict[str, object]] = []
        for book in self._all_books:
            title = str(book.get("title", "")).lower()
            author = str(book.get("author", "")).lower()
            genre = str(book.get("genre", "")).lower()
            available = int(book.get("available", 0) or 0)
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
        available = int(book.get("available", 0) or 0)
        total = int(book.get("total_copies", 0) or 0)

        card = QFrame()
        card.setObjectName("bookCard")
        card.setProperty("selected", book_id == self._selected_book_id)
        card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        card.setMinimumHeight(260)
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

        availability = QLabel(f"{available} available / {total} total")
        availability.setObjectName("availableBadge" if available > 0 else "unavailableBadge")
        layout.addWidget(availability)

        actions = QHBoxLayout()
        select_btn = QPushButton("Select")
        select_btn.setObjectName("secondaryButton")
        details_btn = QPushButton("Details")
        details_btn.setObjectName("secondaryButton")
        borrow_btn = QPushButton("Borrow")
        borrow_btn.setVisible(self._catalog_borrow_visible)
        borrow_btn.setEnabled(available > 0)
        select_btn.clicked.connect(lambda _checked=False, bid=book_id: self._select_book_card(bid))
        details_btn.clicked.connect(lambda _checked=False, bid=book_id: self._open_book_details(bid))
        borrow_btn.clicked.connect(lambda _checked=False, bid=book_id: self._on_borrow_clicked(bid))
        actions.addWidget(select_btn)
        actions.addWidget(details_btn)
        actions.addWidget(borrow_btn)
        layout.addLayout(actions)
        return card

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
            values = [
                str(loan.get("book_title", "")),
                str(loan.get("username", "")) if is_librarian else str(loan.get("username", "Me")),
                str(loan.get("borrowed_at", "")),
                "Active" if loan.get("is_active") else "Returned",
            ]
            for col, value in enumerate(values):
                item = QTableWidgetItem(value)
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                self.loans_table.setItem(row_idx, col, item)
            if loan.get("is_active"):
                return_btn = QPushButton("Return")
                return_btn.clicked.connect(
                    lambda _checked=False, loan_id=str(loan.get("id", "")): self._on_return_clicked(
                        loan_id
                    )
                )
                self.loans_table.setCellWidget(row_idx, 4, return_btn)
            else:
                returned_label = QLabel("Completed")
                returned_label.setObjectName("returnedBadge")
                returned_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
                self.loans_table.setCellWidget(row_idx, 4, returned_label)

    def _on_return_clicked(self, loan_id: str) -> None:
        if self.presenter:
            self.presenter.handle_return(loan_id)

    def display_dashboard(self, stats: dict[str, object], role: str) -> None:
        if role == "Librarian":
            self.stat_cards["primary"].setText(str(stats.get("total_books", 0)))
            self.stat_cards["secondary"].setText(str(stats.get("available_copies", 0)))
            self.stat_cards["tertiary"].setText(str(stats.get("active_loans", 0)))
            self.stat_cards["quaternary"].setText(str(stats.get("registered_users", 0)))
            genre_data = stats.get("genre_distribution", [])
            status_data = stats.get("availability_distribution", [])
        else:
            self.stat_cards["primary"].setText(str(stats.get("active_loans", 0)))
            self.stat_cards["secondary"].setText(str(stats.get("returned_loans", 0)))
            self.stat_cards["tertiary"].setText(str(stats.get("favorite_genre") or "-"))
            self.stat_cards["quaternary"].setText("Reader")
            genre_data = stats.get("genre_distribution", [])
            status_data = stats.get("loan_status_distribution", [])
        self._replace_chart(self.genre_chart_layout, self._make_pie_chart(genre_data))
        self._replace_chart(self.status_chart_layout, self._make_bar_chart(status_data))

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
        chart.legend().setAlignment(Qt.AlignmentFlag.AlignBottom)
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
        axis_x = QBarCategoryAxis()
        axis_x.append(labels)
        axis_y = QValueAxis()
        axis_y.setRange(0, max(values + [1]))
        chart.addAxis(axis_x, Qt.AlignmentFlag.AlignBottom)
        chart.addAxis(axis_y, Qt.AlignmentFlag.AlignLeft)
        series.attachAxis(axis_x)
        series.attachAxis(axis_y)
        chart.legend().setVisible(False)
        chart.setBackgroundVisible(False)
        view = QChartView(chart)
        view.setRenderHint(QPainter.RenderHint.Antialiasing)
        return view

    def pick_user_for_assignment(self, users: list[dict[str, str]]) -> dict[str, str] | None:
        if not users:
            return None

        dialog = QDialog(self)
        dialog.setWindowTitle("Assign Book to User")
        apply_window_branding(dialog)
        layout = QVBoxLayout(dialog)
        combo = QComboBox()
        for user in users:
            combo.addItem(f"{user['username']} ({user['role']})", user)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        layout.addWidget(QLabel("Select a registered user account:"))
        layout.addWidget(combo)
        layout.addWidget(buttons)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)

        if dialog.exec() != QDialog.DialogCode.Accepted:
            return None
        data = combo.currentData()
        return data if isinstance(data, dict) else None
