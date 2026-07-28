import sys
import ctypes
from pathlib import Path

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QDialog

_FRONTEND_DIR = Path(__file__).resolve().parent
if str(_FRONTEND_DIR) not in sys.path:
    sys.path.insert(0, str(_FRONTEND_DIR))

from presenters.login_presenter import LoginPresenter
from presenters.main_presenter import BookLibraryPresenter
from ui.branding import app_icon
from ui.theme import apply_theme
from views.login_view import LoginView
from views.main_view import BookLibraryView


class SmartBookApp:
    def __init__(self) -> None:
        self.main_view: BookLibraryView | None = None
        self.main_presenter: BookLibraryPresenter | None = None

    def start_login_flow(self) -> None:
        login_view = LoginView()
        login_presenter = LoginPresenter(login_view)
        if login_view.exec() != QDialog.DialogCode.Accepted or login_presenter.session is None:
            QApplication.quit()
            return

        self.main_view = BookLibraryView()
        self.main_presenter = BookLibraryPresenter(
            self.main_view,
            login_presenter.session,
            on_logout=self.start_login_flow,
        )
        self.main_view.show()
        QTimer.singleShot(0, self.main_presenter.start_initial_load)


def main() -> None:
    if sys.platform == "win32":
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
            "SmartBookHaven.Desktop"
        )
    app = QApplication(sys.argv)
    app.setWindowIcon(app_icon())
    apply_theme(app, dark=True)

    controller = SmartBookApp()
    controller.start_login_flow()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
