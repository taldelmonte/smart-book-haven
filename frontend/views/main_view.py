from PySide6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                             QPushButton, QTableWidget, QTableWidgetItem, 
                             QLineEdit, QLabel, QHeaderView)
from PySide6.QtCore import Slot

class BookLibraryView(QMainWindow):
    def __init__(self):
        super().__init__()
        self.presenter = None
        self.init_ui()
        
    def init_ui(self):
        self.setWindowTitle("Smart Book Haven - Library Dashboard")
        self.resize(800, 600)
        
        # Main Layout Setup
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        main_layout = QVBoxLayout(main_widget)
        
        # Top Section: Controls
        top_layout = QHBoxLayout()
        self.refresh_btn = QPushButton("Fetch Library Catalog")
        top_layout.addWidget(self.refresh_btn)
        main_layout.addLayout(top_layout)
        
        # Center Section: Table Representation (Query Side)
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["Book ID", "Title", "Author", "Available Stock"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        main_layout.addWidget(self.table)
        
        # Bottom Section: Command Input Form (Write Side)
        form_layout = QHBoxLayout()
        self.title_input = QLineEdit()
        self.title_input.setPlaceholderText("Book Title")
        self.author_input = QLineEdit()
        self.author_input.setPlaceholderText("Author")
        self.add_btn = QPushButton("Append New Book")
        
        form_layout.addWidget(QLabel("Add Book:"))
        form_layout.addWidget(self.title_input)
        form_layout.addWidget(self.author_input)
        form_layout.addWidget(self.add_btn)
        main_layout.addLayout(form_layout)
        
        # Signal Connections to Intermediary Presenter
        self.refresh_btn.clicked.connect(self.on_refresh_clicked)
        self.add_btn.clicked.connect(self.on_add_clicked)

    def set_presenter(self, presenter):
        self.presenter = presenter

    def on_refresh_clicked(self):
        if self.presenter:
            self.presenter.handle_refresh()

    def on_add_clicked(self):
        if self.presenter and self.title_input.text() and self.author_input.text():
            self.presenter.handle_add_book(
                self.title_input.text(), 
                self.author_input.text()
            )
            self.title_input.clear()
            self.author_input.clear()

    def display_books(self, books_list: list):
        """Populates the GUI table with refreshed query state."""
        self.table.setRowCount(0)
        for row_idx, book in enumerate(books_list):
            self.table.insertRow(row_idx)
            self.table.setItem(row_idx, 0, QTableWidgetItem(str(book.get("id"))))
            self.table.setItem(row_idx, 1, QTableWidgetItem(book.get("title")))
            self.table.setItem(row_idx, 2, QTableWidgetItem(book.get("author")))
            self.table.setItem(row_idx, 3, QTableWidgetItem(str(book.get("available", 0))))
            