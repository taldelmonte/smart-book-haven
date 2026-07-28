import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication, QDialog

_FRONTEND_DIR = Path(__file__).resolve().parent
if str(_FRONTEND_DIR) not in sys.path:
    sys.path.insert(0, str(_FRONTEND_DIR))

from presenters.login_presenter import LoginPresenter
from presenters.main_presenter import BookLibraryPresenter
from ui.theme import apply_theme
from views.login_view import LoginView
from views.main_view import BookLibraryView


def main() -> None:
    app = QApplication(sys.argv)
    apply_theme(app, dark=True)

    login_view = LoginView()
    login_presenter = LoginPresenter(login_view)
    if login_view.exec() != QDialog.DialogCode.Accepted or login_presenter.session is None:
        sys.exit(0)

    view = BookLibraryView()
    BookLibraryPresenter(view, login_presenter.session)

    view.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
