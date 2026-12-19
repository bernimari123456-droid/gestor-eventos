"""Temas QSS estilo Fluent Design (claro / oscuro)."""
from __future__ import annotations

DARK_QSS = """
* { font-family: "Segoe UI", "Inter", sans-serif; font-size: __FS__px; }
QMainWindow, QDialog { background: #202020; }
QWidget#central { background: #202020; }
QWidget#sidebar { background: #2b2b2b; border-right: 1px solid #383838; }
QPushButton#navButton {
    background: transparent; border: none; border-radius: 6px;
    text-align: left; padding: 10px 14px; color: #c5c5c5;
}
QPushButton#navButton:hover { background: #383838; color: #ffffff; }
QPushButton#navButton[active="true"] { background: #3f3f46; color: #ffffff; font-weight: 600; }
QPushButton#navButton { border-left: 3px solid transparent; }
QPushButton#navButton[active="true"][page="dashboard"] { border-left-color: #4cc2ff; }
QPushButton#navButton[active="true"][page="people"] { border-left-color: #6ccb5f; }
QPushButton#navButton[active="true"][page="events"] { border-left-color: #ff9f43; }
QPushButton#navButton[active="true"][page="tools"] { border-left-color: #b388ff; }
QPushButton#navButton[active="true"][page="agencia"] { border-left-color: #ec407a; }
QPushButton#navButton[active="true"][page="capacitacion"] { border-left-color: #26c6da; }
QPushButton {
    background: #3f3f46; border: 1px solid #4a4a4a; border-radius: 6px;
    padding: 7px 14px; color: #ffffff;
}
QPushButton:hover { background: #50505a; }
QPushButton:pressed { background: #2d2d30; }
QPushButton:disabled { color: #777; background: #2d2d30; }
QPushButton#primary { background: #4cc2ff; border: none; color: #00263a; font-weight: 600; }
QPushButton#primary:hover { background: #7cd4ff; }
QPushButton#danger { background: #c42b1c; border: none; }
QPushButton#danger:hover { background: #e81123; }
QLineEdit, QComboBox, QSpinBox, QDateTimeEdit, QPlainTextEdit, QTextEdit {
    background: #2d2d30; border: 1px solid #3f3f46; border-radius: 6px;
    padding: 6px 8px; color: #ffffff; selection-background-color: #4cc2ff;
}
QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDateTimeEdit:focus,
QPlainTextEdit:focus, QTextEdit:focus { border: 1px solid #4cc2ff; }
QComboBox::drop-down { border: none; width: 24px; }
QComboBox QAbstractItemView { background: #2d2d30; color: #fff; border: 1px solid #3f3f46; selection-background-color: #4cc2ff; }
QTableWidget, QTableView, QListWidget, QTreeWidget {
    background: #252526; alternate-background-color: #2a2a2b; gridline-color: #3a3a3a;
    border: 1px solid #3a3a3a; border-radius: 8px; color: #ffffff;
}
QHeaderView::section {
    background: #2d2d30; color: #c5c5c5; border: none; padding: 6px;
    border-bottom: 1px solid #3a3a3a; font-weight: 600;
}
QTableWidget::item:selected, QListWidget::item:selected { background: #4cc2ff; color: #00263a; }
QLabel#cardTitle { color: #9d9d9d; font-size: __FS_SM__px; }
QLabel#cardValue { font-size: __FS_LG__px; font-weight: 700; color: #ffffff; }
QLabel#sectionTitle { font-size: __FS_TITLE__px; font-weight: 600; color: #ffffff; }
QLabel#muted { color: #9d9d9d; }
QProgressBar {
    background: #2d2d30; border: none; border-radius: 5px; height: 8px;
    text-align: center; color: transparent;
}
QProgressBar::chunk { background: #4cc2ff; border-radius: 5px; }
QProgressBar#danger::chunk { background: #e81123; }
QCheckBox, QRadioButton { color: #ffffff; spacing: 6px; }
QTabWidget::pane { border: 1px solid #3a3a3a; border-radius: 8px; background: #252526; }
QTabBar::tab {
    background: #2d2d30; color: #c5c5c5; padding: 8px 16px;
    border-top-left-radius: 6px; border-top-right-radius: 6px;
}
QTabBar::tab:selected { background: #252526; color: #ffffff; }
QScrollBar:vertical { background: transparent; width: 10px; }
QScrollBar::handle:vertical { background: #4a4a4a; border-radius: 5px; min-height: 30px; }
QScrollBar::handle:vertical:hover { background: #5a5a5a; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0; }
QScrollBar:horizontal { background: transparent; height: 10px; }
QScrollBar::handle:horizontal { background: #4a4a4a; border-radius: 5px; min-width: 30px; }
QMessageBox { background: #2b2b2b; }
"""

LIGHT_QSS = """
* { font-family: "Segoe UI", "Inter", sans-serif; font-size: __FS__px; }
QMainWindow, QDialog { background: #f3f3f3; }
QWidget#central { background: #f3f3f3; }
QWidget#sidebar { background: #ebebeb; border-right: 1px solid #d8d8d8; }
QPushButton#navButton {
    background: transparent; border: none; border-radius: 6px;
    text-align: left; padding: 10px 14px; color: #424242;
}
QPushButton#navButton:hover { background: #e0e0e0; color: #000000; }
QPushButton#navButton[active="true"] { background: #ffffff; color: #000000; font-weight: 600; }
QPushButton#navButton { border-left: 3px solid transparent; }
QPushButton#navButton[active="true"][page="dashboard"] { border-left-color: #4cc2ff; }
QPushButton#navButton[active="true"][page="people"] { border-left-color: #6ccb5f; }
QPushButton#navButton[active="true"][page="events"] { border-left-color: #ff9f43; }
QPushButton#navButton[active="true"][page="tools"] { border-left-color: #b388ff; }
QPushButton#navButton[active="true"][page="agencia"] { border-left-color: #ec407a; }
QPushButton#navButton[active="true"][page="capacitacion"] { border-left-color: #26c6da; }
QPushButton {
    background: #ffffff; border: 1px solid #d1d1d1; border-radius: 6px;
    padding: 7px 14px; color: #1b1b1b;
}
QPushButton:hover { background: #f0f0f0; border-color: #b5b5b5; }
QPushButton:pressed { background: #e1e1e1; }
QPushButton:disabled { color: #999; background: #f0f0f0; }
QPushButton#primary { background: #0067c0; border: none; color: #ffffff; font-weight: 600; }
QPushButton#primary:hover { background: #1975c5; }
QPushButton#danger { background: #c42b1c; border: none; color: #ffffff; }
QPushButton#danger:hover { background: #e81123; }
QLineEdit, QComboBox, QSpinBox, QDateTimeEdit, QPlainTextEdit, QTextEdit {
    background: #ffffff; border: 1px solid #d1d1d1; border-radius: 6px;
    padding: 6px 8px; color: #1b1b1b; selection-background-color: #0067c0;
}
QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDateTimeEdit:focus,
QPlainTextEdit:focus, QTextEdit:focus { border: 1px solid #0067c0; }
QComboBox::drop-down { border: none; width: 24px; }
QComboBox QAbstractItemView { background: #ffffff; color: #1b1b1b; border: 1px solid #d1d1d1; selection-background-color: #0067c0; }
QTableWidget, QTableView, QListWidget, QTreeWidget {
    background: #ffffff; alternate-background-color: #fafafa; gridline-color: #e5e5e5;
    border: 1px solid #e0e0e0; border-radius: 8px; color: #1b1b1b;
}
QHeaderView::section {
    background: #f5f5f5; color: #424242; border: none; padding: 6px;
    border-bottom: 1px solid #e0e0e0; font-weight: 600;
}
QTableWidget::item:selected, QListWidget::item:selected { background: #0067c0; color: #ffffff; }
QLabel#cardTitle { color: #666666; font-size: __FS_SM__px; }
QLabel#cardValue { font-size: __FS_LG__px; font-weight: 700; color: #1b1b1b; }
QLabel#sectionTitle { font-size: __FS_TITLE__px; font-weight: 600; color: #1b1b1b; }
QLabel#muted { color: #666666; }
QProgressBar {
    background: #e5e5e5; border: none; border-radius: 5px; height: 8px;
    text-align: center; color: transparent;
}
QProgressBar::chunk { background: #0067c0; border-radius: 5px; }
QProgressBar#danger::chunk { background: #c42b1c; }
QCheckBox, QRadioButton { color: #1b1b1b; spacing: 6px; }
QTabWidget::pane { border: 1px solid #e0e0e0; border-radius: 8px; background: #ffffff; }
QTabBar::tab {
    background: #ebebeb; color: #424242; padding: 8px 16px;
    border-top-left-radius: 6px; border-top-right-radius: 6px;
}
QTabBar::tab:selected { background: #ffffff; color: #1b1b1b; }
QScrollBar:vertical { background: transparent; width: 10px; }
QScrollBar::handle:vertical { background: #c5c5c5; border-radius: 5px; min-height: 30px; }
QScrollBar::handle:vertical:hover { background: #a8a8a8; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0; }
QScrollBar:horizontal { background: transparent; height: 10px; }
QScrollBar::handle:horizontal { background: #c5c5c5; border-radius: 5px; min-width: 30px; }
QMessageBox { background: #f3f3f3; }
"""


FONT_SIZES = {
    "Pequeño": 11,
    "Normal": 13,
    "Grande": 16,
    "Muy grande": 20,
}


def apply_theme(app, mode: str = "dark", font_size: int = 13) -> None:
    qss = DARK_QSS if mode == "dark" else LIGHT_QSS
    fs = max(9, int(font_size))
    qss = (qss
           .replace("__FS_TITLE__", str(fs + 5))
           .replace("__FS_LG__", str(fs * 2))
           .replace("__FS_SM__", str(max(8, fs - 1)))
           .replace("__FS__", str(fs)))
    app.setStyleSheet(qss)
    font = app.font()
    font.setPointSize(max(7, round(fs * 0.75)))
    font.setFamilies(["Segoe UI", "Inter", "sans-serif"])
    app.setFont(font)
