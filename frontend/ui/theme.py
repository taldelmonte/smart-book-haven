from pathlib import Path

from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication


LIGHT_THEME = """
QMainWindow, QDialog, QWidget {
    background-color: #f4f7fb;
    color: #1f2937;
    font-family: "Segoe UI", "Inter", sans-serif;
    font-size: 13pt;
}
QTabWidget::pane {
    border: 1px solid #d8e0ea;
    border-radius: 12px;
    background: #ffffff;
    top: -1px;
}
QTabBar::tab {
    background: #e8eef6;
    color: #334155;
    padding: 10px 18px;
    margin-right: 4px;
    border-top-left-radius: 10px;
    border-top-right-radius: 10px;
}
QTabBar::tab:selected {
    background: #ffffff;
    color: #0f172a;
    font-weight: 600;
}
QGroupBox {
    border: 1px solid #d8e0ea;
    border-radius: 12px;
    margin-top: 12px;
    padding: 14px;
    background: #ffffff;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 6px;
    color: #475569;
}
QLineEdit, QTextEdit, QTableWidget {
    background: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 10px;
    padding: 8px 10px;
    selection-background-color: #4f8cff;
}
QComboBox {
    background: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 10px;
    padding: 8px 34px 8px 12px;
    min-height: 20px;
    selection-background-color: #4f8cff;
}
QComboBox:hover {
    border: 1px solid #93c5fd;
}
QComboBox:focus {
    border: 1px solid #4f8cff;
}
QComboBox::drop-down {
    subcontrol-origin: padding;
    subcontrol-position: center right;
    width: 28px;
    border: none;
    background: transparent;
}
QComboBox::drop-down:hover {
    background: #e8eef6;
    border-top-right-radius: 9px;
    border-bottom-right-radius: 9px;
}
QComboBox::down-arrow {
    image: url({CHEVRON_DOWN});
    width: 12px;
    height: 12px;
}
QComboBox QAbstractItemView {
    background: #ffffff;
    border: 1px solid #d8e0ea;
    border-radius: 10px;
    selection-background-color: #dbeafe;
    selection-color: #0f172a;
    outline: 0;
    padding: 4px;
}
QSpinBox {
    background: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 10px;
    padding: 8px 30px 8px 12px;
    min-height: 20px;
    selection-background-color: #4f8cff;
}
QSpinBox:hover {
    border: 1px solid #93c5fd;
}
QSpinBox:focus {
    border: 1px solid #4f8cff;
}
QSpinBox::up-button, QSpinBox::down-button {
    subcontrol-origin: border;
    width: 22px;
    border: none;
    background: transparent;
}
QSpinBox::up-button {
    subcontrol-position: top right;
    margin: 3px 4px 0 0;
    border-top-right-radius: 8px;
}
QSpinBox::down-button {
    subcontrol-position: bottom right;
    margin: 0 4px 3px 0;
    border-bottom-right-radius: 8px;
}
QSpinBox::up-button:hover, QSpinBox::down-button:hover {
    background: #e8eef6;
}
QSpinBox::up-arrow {
    image: url({CHEVRON_UP});
    width: 10px;
    height: 10px;
}
QSpinBox::down-arrow {
    image: url({CHEVRON_DOWN});
    width: 10px;
    height: 10px;
}
QProgressBar#readingGoalBar {
    background: #e8eef6;
    border: none;
    border-radius: 10px;
    text-align: center;
    color: #0f172a;
    font-weight: 700;
    min-height: 18px;
    max-height: 18px;
}
QProgressBar#readingGoalBar::chunk {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #38bdf8, stop:1 #2563eb);
    border-radius: 10px;
}
QLabel#trendingBadge {
    background: #fff7ed;
    color: #c2410c;
    border-radius: 13px;
    padding: 5px 10px;
    font-weight: 800;
}
QLabel#popularBadge {
    background: #ecfeff;
    color: #0e7490;
    border-radius: 13px;
    padding: 5px 10px;
    font-weight: 700;
}
QPushButton {
    background-color: #4f8cff;
    color: white;
    border: none;
    border-radius: 10px;
    padding: 9px 16px;
    font-weight: 600;
}
QPushButton:hover { background-color: #3b7be0; }
QPushButton:pressed { background-color: #2f67c2; }
QPushButton:disabled { background-color: #b8c7df; color: #eef2f7; }
QPushButton#secondaryButton {
    background-color: #e8eef6;
    color: #1e293b;
    border: 1px solid #cbd5e1;
}
QPushButton#dangerButton {
    background-color: #ef4444;
}
QPushButton#dangerButton:hover { background-color: #dc2626; }
QHeaderView::section {
    background-color: #eef3f9;
    color: #334155;
    padding: 8px;
    border: none;
    font-weight: 600;
}
QTableWidget {
    gridline-color: #e2e8f0;
    alternate-background-color: #f8fafc;
}
QStatusBar {
    background: #ffffff;
    border-top: 1px solid #d8e0ea;
}
QFrame#sidebar {
    background: #ffffff;
    border-right: 1px solid #d8e0ea;
}
QLabel#brandLabel {
    color: #0f172a;
    font-size: 15pt;
    font-weight: 800;
    line-height: 1.25;
    padding: 4px 2px 10px 2px;
}
QScrollBar:vertical {
    background: transparent;
    width: 10px;
    margin: 4px 2px 4px 2px;
    border-radius: 5px;
}
QScrollBar::handle:vertical {
    background: #94a3b8;
    min-height: 28px;
    border-radius: 5px;
}
QScrollBar::handle:vertical:hover {
    background: #64748b;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0;
    border: none;
}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
    background: transparent;
}
QScrollBar:horizontal {
    background: transparent;
    height: 10px;
    margin: 2px 4px 2px 4px;
    border-radius: 5px;
}
QScrollBar::handle:horizontal {
    background: #94a3b8;
    min-width: 28px;
    border-radius: 5px;
}
QScrollBar::handle:horizontal:hover {
    background: #64748b;
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0;
    border: none;
}
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {
    background: transparent;
}
QLabel#overdueBadge {
    background: #fee2e2;
    color: #b91c1c;
    border-radius: 13px;
    padding: 6px 10px;
    font-weight: 800;
}
QLabel#dueSoonBadge {
    background: #dcfce7;
    color: #166534;
    border-radius: 13px;
    padding: 6px 10px;
    font-weight: 700;
}
QFrame#portalCard {
    background: #ffffff;
    border: 1px solid #d8e0ea;
    border-radius: 18px;
}
QFrame#portalCard:hover {
    border: 1px solid #93c5fd;
}
QLabel#brandIcon, QLabel#loginLogo {
    background: transparent;
}
QFrame#topHeader, QFrame#statCard {
    background: #ffffff;
    border: 1px solid #d8e0ea;
    border-radius: 18px;
}
QLabel#pageTitle {
    color: #0f172a;
    font-size: 24pt;
    font-weight: 800;
}
QLabel#mutedLabel {
    color: #64748b;
}
QLabel#userBadge {
    background: #e8eef6;
    color: #1e293b;
    border-radius: 14px;
    padding: 8px 12px;
    font-weight: 600;
}
QLabel#statValue {
    color: #2563eb;
    font-size: 28pt;
    font-weight: 800;
}
QPushButton#navButton {
    background: transparent;
    color: #334155;
    text-align: left;
    padding: 12px 14px;
    border-radius: 12px;
}
QPushButton#navButton:hover {
    background: #eef3f9;
    color: #0f172a;
}
QFrame#catalogHero {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #dbeafe, stop:1 #f5d0fe);
    border: 1px solid #c7d2fe;
    border-radius: 22px;
}
QLabel#heroTitle {
    color: #0f172a;
    font-size: 26pt;
    font-weight: 900;
}
QFrame#filterBar {
    background: #ffffff;
    border: 1px solid #d8e0ea;
    border-radius: 18px;
}
QScrollArea#catalogScroll {
    border: none;
    background: transparent;
}
QFrame#bookCard {
    background: #ffffff;
    border: 1px solid #d8e0ea;
    border-radius: 20px;
}
QFrame#bookCard:hover {
    border: 1px solid #93c5fd;
    background: #fbfdff;
}
QFrame#bookCard[selected="true"] {
    border: 2px solid #2563eb;
}
QFrame#recommendationCard {
    background: #ffffff;
    border: 1px solid #d8e0ea;
    border-radius: 12px;
}
QFrame#recommendationCard:hover {
    border: 1px solid #93c5fd;
    background: #f8fbff;
}
QLabel#recommendationTitle {
    color: #0f172a;
    font-size: 12pt;
    font-weight: 700;
}
QLabel#coverPlaceholder {
    border-radius: 14px;
    background: #e2e8f0;
}
QLabel#bookTitle {
    color: #0f172a;
    font-size: 17pt;
    font-weight: 800;
}
QLabel#genreBadge, QLabel#availableBadge, QLabel#unavailableBadge, QLabel#returnedBadge, QLabel#countPill {
    border-radius: 13px;
    padding: 6px 10px;
    font-weight: 700;
}
QLabel#genreBadge {
    background: #eef2ff;
    color: #3730a3;
}
QLabel#availableBadge {
    background: #dcfce7;
    color: #166534;
}
QLabel#unavailableBadge {
    background: #fee2e2;
    color: #991b1b;
}
QLabel#returnedBadge {
    background: #e2e8f0;
    color: #334155;
}
QLabel#countPill {
    background: #eff6ff;
    color: #1d4ed8;
}
QLabel#emptyState {
    color: #64748b;
    font-size: 16pt;
    padding: 42px;
}
QFrame#filterDrawer {
    background: #ffffff;
    border: 1px solid #d8e0ea;
    border-radius: 18px;
}
QLabel#filterTitle {
    color: #0f172a;
    font-size: 16pt;
    font-weight: 800;
}
QPushButton#chatFab {
    background: #2563eb;
    border: 3px solid #ffffff;
    border-radius: 29px;
    font-size: 14pt;
    font-weight: 800;
}
QPushButton#chatFab:hover { background: #1d4ed8; }
QDialog#aiChatDialog { background: #f8fafc; }
QLabel#chatTitle {
    color: #0f172a;
    font-size: 20pt;
    font-weight: 800;
}
QTextEdit#chatHistory {
    background: #ffffff;
    border: 1px solid #d8e0ea;
    border-radius: 14px;
    padding: 12px;
}
"""

DARK_THEME = """
QMainWindow, QDialog, QWidget {
    background-color: #0f172a;
    color: #e2e8f0;
    font-family: "Segoe UI", "Inter", sans-serif;
    font-size: 13pt;
}
QTabWidget::pane {
    border: 1px solid #243044;
    border-radius: 12px;
    background: #111827;
    top: -1px;
}
QTabBar::tab {
    background: #1e293b;
    color: #cbd5e1;
    padding: 10px 18px;
    margin-right: 4px;
    border-top-left-radius: 10px;
    border-top-right-radius: 10px;
}
QTabBar::tab:selected {
    background: #111827;
    color: #f8fafc;
    font-weight: 600;
}
QGroupBox {
    border: 1px solid #243044;
    border-radius: 12px;
    margin-top: 12px;
    padding: 14px;
    background: #111827;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 6px;
    color: #94a3b8;
}
QLineEdit, QTextEdit, QTableWidget {
    background: #0b1220;
    border: 1px solid #334155;
    border-radius: 10px;
    padding: 8px 10px;
    color: #e2e8f0;
    selection-background-color: #4f8cff;
}
QComboBox {
    background: #0b1220;
    border: 1px solid #334155;
    border-radius: 10px;
    padding: 8px 34px 8px 12px;
    min-height: 20px;
    color: #e2e8f0;
    selection-background-color: #4f8cff;
}
QComboBox:hover {
    border: 1px solid #64748b;
}
QComboBox:focus {
    border: 1px solid #4f8cff;
}
QComboBox::drop-down {
    subcontrol-origin: padding;
    subcontrol-position: center right;
    width: 28px;
    border: none;
    background: transparent;
}
QComboBox::drop-down:hover {
    background: #1e293b;
    border-top-right-radius: 9px;
    border-bottom-right-radius: 9px;
}
QComboBox::down-arrow {
    image: url({CHEVRON_DOWN_DARK});
    width: 12px;
    height: 12px;
}
QComboBox QAbstractItemView {
    background: #111827;
    border: 1px solid #334155;
    border-radius: 10px;
    selection-background-color: #1e3a8a;
    selection-color: #f8fafc;
    color: #e2e8f0;
    outline: 0;
    padding: 4px;
}
QSpinBox {
    background: #0b1220;
    border: 1px solid #334155;
    border-radius: 10px;
    padding: 8px 30px 8px 12px;
    min-height: 20px;
    color: #e2e8f0;
    selection-background-color: #4f8cff;
}
QSpinBox:hover {
    border: 1px solid #64748b;
}
QSpinBox:focus {
    border: 1px solid #4f8cff;
}
QSpinBox::up-button, QSpinBox::down-button {
    subcontrol-origin: border;
    width: 22px;
    border: none;
    background: transparent;
}
QSpinBox::up-button {
    subcontrol-position: top right;
    margin: 3px 4px 0 0;
    border-top-right-radius: 8px;
}
QSpinBox::down-button {
    subcontrol-position: bottom right;
    margin: 0 4px 3px 0;
    border-bottom-right-radius: 8px;
}
QSpinBox::up-button:hover, QSpinBox::down-button:hover {
    background: #1e293b;
}
QSpinBox::up-arrow {
    image: url({CHEVRON_UP_DARK});
    width: 10px;
    height: 10px;
}
QSpinBox::down-arrow {
    image: url({CHEVRON_DOWN_DARK});
    width: 10px;
    height: 10px;
}
QProgressBar#readingGoalBar {
    background: #1e293b;
    border: none;
    border-radius: 10px;
    text-align: center;
    color: #e2e8f0;
    font-weight: 700;
    min-height: 18px;
    max-height: 18px;
}
QProgressBar#readingGoalBar::chunk {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #38bdf8, stop:1 #2563eb);
    border-radius: 10px;
}
QLabel#trendingBadge {
    background: #7c2d12;
    color: #ffedd5;
    border-radius: 13px;
    padding: 5px 10px;
    font-weight: 800;
}
QLabel#popularBadge {
    background: #164e63;
    color: #cffafe;
    border-radius: 13px;
    padding: 5px 10px;
    font-weight: 700;
}
QPushButton {
    background-color: #4f8cff;
    color: white;
    border: none;
    border-radius: 10px;
    padding: 9px 16px;
    font-weight: 600;
}
QPushButton:hover { background-color: #3b7be0; }
QPushButton:pressed { background-color: #2f67c2; }
QPushButton:disabled { background-color: #334155; color: #64748b; }
QPushButton#secondaryButton {
    background-color: #1e293b;
    color: #e2e8f0;
    border: 1px solid #334155;
}
QPushButton#dangerButton {
    background-color: #ef4444;
}
QPushButton#dangerButton:hover { background-color: #dc2626; }
QHeaderView::section {
    background-color: #1e293b;
    color: #cbd5e1;
    padding: 8px;
    border: none;
    font-weight: 600;
}
QTableWidget {
    gridline-color: #243044;
    alternate-background-color: #0b1220;
}
QStatusBar {
    background: #111827;
    border-top: 1px solid #243044;
}
QFrame#sidebar {
    background: #0b1220;
    border-right: 1px solid #243044;
}
QLabel#brandLabel {
    color: #f8fafc;
    font-size: 15pt;
    font-weight: 800;
    line-height: 1.25;
    padding: 4px 2px 10px 2px;
}
QScrollBar:vertical {
    background: transparent;
    width: 10px;
    margin: 4px 2px 4px 2px;
    border-radius: 5px;
}
QScrollBar::handle:vertical {
    background: #475569;
    min-height: 28px;
    border-radius: 5px;
}
QScrollBar::handle:vertical:hover {
    background: #64748b;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0;
    border: none;
}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
    background: transparent;
}
QScrollBar:horizontal {
    background: transparent;
    height: 10px;
    margin: 2px 4px 2px 4px;
    border-radius: 5px;
}
QScrollBar::handle:horizontal {
    background: #475569;
    min-width: 28px;
    border-radius: 5px;
}
QScrollBar::handle:horizontal:hover {
    background: #64748b;
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0;
    border: none;
}
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {
    background: transparent;
}
QLabel#overdueBadge {
    background: #7f1d1d;
    color: #fecaca;
    border-radius: 13px;
    padding: 6px 10px;
    font-weight: 800;
}
QLabel#dueSoonBadge {
    background: #14532d;
    color: #dcfce7;
    border-radius: 13px;
    padding: 6px 10px;
    font-weight: 700;
}
QFrame#portalCard {
    background: #111827;
    border: 1px solid #243044;
    border-radius: 18px;
}
QFrame#portalCard:hover {
    border: 1px solid #3b82f6;
}
QLabel#brandIcon, QLabel#loginLogo {
    background: transparent;
}
QFrame#topHeader, QFrame#statCard {
    background: #111827;
    border: 1px solid #243044;
    border-radius: 18px;
}
QLabel#pageTitle {
    color: #f8fafc;
    font-size: 24pt;
    font-weight: 800;
}
QLabel#mutedLabel {
    color: #94a3b8;
}
QLabel#userBadge {
    background: #1e293b;
    color: #e2e8f0;
    border-radius: 14px;
    padding: 8px 12px;
    font-weight: 600;
}
QLabel#statValue {
    color: #60a5fa;
    font-size: 28pt;
    font-weight: 800;
}
QPushButton#navButton {
    background: transparent;
    color: #cbd5e1;
    text-align: left;
    padding: 12px 14px;
    border-radius: 12px;
}
QPushButton#navButton:hover {
    background: #1e293b;
    color: #f8fafc;
}
QFrame#catalogHero {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #172554, stop:1 #581c87);
    border: 1px solid #334155;
    border-radius: 22px;
}
QLabel#heroTitle {
    color: #f8fafc;
    font-size: 26pt;
    font-weight: 900;
}
QFrame#filterBar {
    background: #111827;
    border: 1px solid #243044;
    border-radius: 18px;
}
QScrollArea#catalogScroll {
    border: none;
    background: transparent;
}
QFrame#bookCard {
    background: #111827;
    border: 1px solid #243044;
    border-radius: 20px;
}
QFrame#bookCard:hover {
    border: 1px solid #3b82f6;
    background: #172033;
}
QFrame#bookCard[selected="true"] {
    border: 2px solid #60a5fa;
}
QFrame#recommendationCard {
    background: #111827;
    border: 1px solid #243044;
    border-radius: 12px;
}
QFrame#recommendationCard:hover {
    border: 1px solid #3b82f6;
    background: #172033;
}
QLabel#recommendationTitle {
    color: #f8fafc;
    font-size: 12pt;
    font-weight: 700;
}
QLabel#coverPlaceholder {
    border-radius: 14px;
    background: #1e293b;
}
QLabel#bookTitle {
    color: #f8fafc;
    font-size: 17pt;
    font-weight: 800;
}
QLabel#genreBadge, QLabel#availableBadge, QLabel#unavailableBadge, QLabel#returnedBadge, QLabel#countPill {
    border-radius: 13px;
    padding: 6px 10px;
    font-weight: 700;
}
QLabel#genreBadge {
    background: #312e81;
    color: #e0e7ff;
}
QLabel#availableBadge {
    background: #14532d;
    color: #dcfce7;
}
QLabel#unavailableBadge {
    background: #7f1d1d;
    color: #fee2e2;
}
QLabel#returnedBadge {
    background: #1e293b;
    color: #cbd5e1;
}
QLabel#countPill {
    background: #1e3a8a;
    color: #dbeafe;
}
QLabel#emptyState {
    color: #94a3b8;
    font-size: 16pt;
    padding: 42px;
}
QFrame#filterDrawer {
    background: #111827;
    border: 1px solid #243044;
    border-radius: 18px;
}
QLabel#filterTitle {
    color: #f8fafc;
    font-size: 16pt;
    font-weight: 800;
}
QPushButton#chatFab {
    background: #2563eb;
    border: 3px solid #0f172a;
    border-radius: 29px;
    font-size: 14pt;
    font-weight: 800;
}
QPushButton#chatFab:hover { background: #3b82f6; }
QDialog#aiChatDialog { background: #0f172a; }
QLabel#chatTitle {
    color: #f8fafc;
    font-size: 20pt;
    font-weight: 800;
}
QTextEdit#chatHistory {
    background: #0b1220;
    border: 1px solid #334155;
    border-radius: 14px;
    padding: 12px;
}
"""


_ICON_DIR = Path(__file__).resolve().parent.parent / "assets" / "icons"


def _resolve_theme_icons(stylesheet: str, *, dark: bool) -> str:
    down = _ICON_DIR / ("chevron-down-dark.svg" if dark else "chevron-down.svg")
    up = _ICON_DIR / ("chevron-up-dark.svg" if dark else "chevron-up.svg")
    return (
        stylesheet.replace("{CHEVRON_DOWN}", down.as_posix())
        .replace("{CHEVRON_UP}", up.as_posix())
        .replace("{CHEVRON_DOWN_DARK}", down.as_posix())
        .replace("{CHEVRON_UP_DARK}", up.as_posix())
    )


def _default_app_font() -> QFont:
    """Return a UI font with a strictly positive point size (avoids QFont warnings)."""
    font = QFont("Segoe UI", 10)
    if font.pointSize() <= 0:
        font.setPointSize(10)
    return font


def apply_theme(app: QApplication, dark: bool = True) -> None:
    app.setFont(_default_app_font())
    raw = DARK_THEME if dark else LIGHT_THEME
    app.setStyleSheet(_resolve_theme_icons(raw, dark=dark))
