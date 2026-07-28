from pathlib import Path

from PySide6.QtCore import QSize
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import QWidget


_ASSET_DIR = Path(__file__).resolve().parent.parent / "assets" / "branding"
_SVG_PATH = _ASSET_DIR / "smart-book-haven.svg"
_ICO_PATH = _SVG_PATH.with_suffix(".ico")


def app_icon() -> QIcon:
    """Create the Qt icon only after QApplication exists."""
    return QIcon(str(_ICO_PATH if _ICO_PATH.exists() else _SVG_PATH))


def logo_pixmap(size: int) -> QPixmap:
    return app_icon().pixmap(QSize(size, size))


def apply_window_branding(window: QWidget) -> None:
    window.setWindowIcon(app_icon())
