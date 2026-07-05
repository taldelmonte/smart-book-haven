import sys
from PySide6.QtWidgets import QApplication
from views.main_view import BookLibraryView
from presenters.main_presenter import BookLibraryPresenter

def main():
    app = QApplication(sys.argv)
    
    # Initialize MVP decoupling architecture components
    view = BookLibraryView()
    presenter = BookLibraryPresenter(view)
    
    # Show user desktop framework instance
    view.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()