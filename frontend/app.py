import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication

_FRONTEND_DIR = Path(__file__).resolve().parent
if str(_FRONTEND_DIR) not in sys.path:
    sys.path.insert(0, str(_FRONTEND_DIR))

from presenters.main_presenter import BookLibraryPresenter
from views.main_view import BookLibraryView


def main() -> None:
    app = QApplication(sys.argv)

    view = BookLibraryView()
    BookLibraryPresenter(view)

    view.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
