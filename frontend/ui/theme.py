from PySide6.QtWidgets import QApplication


LIGHT_THEME = """
QMainWindow, QDialog, QWidget {
    background-color: #f4f7fb;
    color: #1f2937;
    font-family: "Segoe UI", "Inter", sans-serif;
    font-size: 13px;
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
QLineEdit, QSpinBox, QComboBox, QTextEdit, QTableWidget {
    background: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 10px;
    padding: 8px 10px;
    selection-background-color: #4f8cff;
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
"""

DARK_THEME = """
QMainWindow, QDialog, QWidget {
    background-color: #0f172a;
    color: #e2e8f0;
    font-family: "Segoe UI", "Inter", sans-serif;
    font-size: 13px;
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
QLineEdit, QSpinBox, QComboBox, QTextEdit, QTableWidget {
    background: #0b1220;
    border: 1px solid #334155;
    border-radius: 10px;
    padding: 8px 10px;
    color: #e2e8f0;
    selection-background-color: #4f8cff;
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
"""


def apply_theme(app: QApplication, dark: bool = True) -> None:
    app.setStyleSheet(DARK_THEME if dark else LIGHT_THEME)
