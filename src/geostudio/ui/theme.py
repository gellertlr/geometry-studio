"""A light, modern theme that looks the same whatever the desktop is set to."""

from PySide6.QtGui import QColor, QFont, QPalette
from PySide6.QtWidgets import QApplication

ACCENT = "#2563eb"
ACCENT_SOFT = "#e8effd"
INK = "#1f2430"
MUTED = "#6b7280"
LINE = "#e3e6ec"
SURFACE = "#ffffff"
BACKGROUND = "#f3f5f9"
WARNING = "#b45309"

STYLESHEET = f"""
QWidget {{ color: {INK}; }}
QMainWindow, QDialog {{ background: {BACKGROUND}; }}
QMenuBar {{ background: {SURFACE}; padding: 2px 6px; border-bottom: 1px solid {LINE}; }}
QMenuBar::item {{ padding: 5px 10px; border-radius: 6px; background: transparent; }}
QMenuBar::item:selected {{ background: {ACCENT_SOFT}; }}
QMenu {{ background: {SURFACE}; border: 1px solid {LINE}; padding: 6px; border-radius: 8px; }}
QMenu::item {{ padding: 7px 26px 7px 14px; border-radius: 6px; }}
QMenu::item:selected {{ background: {ACCENT_SOFT}; color: {INK}; }}
QMenu::separator {{ height: 1px; background: {LINE}; margin: 5px 8px; }}

QToolBar {{
    background: {SURFACE}; border: none; border-bottom: 1px solid {LINE};
    padding: 8px 10px; spacing: 4px;
}}
QToolBar::separator {{ width: 1px; background: {LINE}; margin: 6px 8px; }}
QToolButton {{
    border: none; border-radius: 8px; padding: 6px 10px; font-weight: 500;
    background: transparent;
}}
QToolButton:hover {{ background: {ACCENT_SOFT}; }}
QToolButton:pressed {{ background: #d6e2fb; }}
QToolButton:checked {{ background: {ACCENT_SOFT}; color: {ACCENT}; }}
QToolButton:disabled {{ color: #b4bac4; }}
QToolButton#primary {{ background: {ACCENT}; color: white; }}
QToolButton#primary:hover {{ background: #1d4fd0; }}
QToolButton::menu-indicator {{ image: none; }}

QPushButton {{
    background: {SURFACE}; border: 1px solid #cfd4dd; border-radius: 8px; padding: 7px 14px;
}}
QPushButton:hover {{ background: {ACCENT_SOFT}; border-color: #aac0f2; }}
QPushButton:pressed {{ background: #d6e2fb; }}
QPushButton:disabled {{ color: #b4bac4; }}
QPushButton#primary {{ background: {ACCENT}; color: white; border-color: {ACCENT}; }}
QPushButton#primary:hover {{ background: #1d4fd0; }}
QPushButton#danger {{ color: #b42318; }}

QLineEdit, QDoubleSpinBox, QSpinBox, QComboBox {{
    background: {SURFACE}; border: 1px solid #cfd4dd; border-radius: 8px; padding: 6px 9px;
    min-height: 20px; selection-background-color: {ACCENT};
}}
QLineEdit:focus, QDoubleSpinBox:focus, QSpinBox:focus, QComboBox:focus {{
    border: 2px solid {ACCENT}; padding: 5px 8px;
}}
QComboBox::drop-down {{ border: none; width: 22px; }}
QComboBox QAbstractItemView {{
    background: {SURFACE}; border: 1px solid {LINE}; selection-background-color: {ACCENT_SOFT};
    selection-color: {INK}; padding: 4px; outline: none;
}}
QCheckBox {{ spacing: 8px; padding: 3px 0; }}
QCheckBox::indicator {{
    width: 18px; height: 18px; border-radius: 5px; border: 1.5px solid #aab1be;
    background: {SURFACE};
}}
QCheckBox::indicator:checked {{ background: {ACCENT}; border-color: {ACCENT}; }}

QGroupBox {{
    background: {SURFACE}; border: 1px solid {LINE}; border-radius: 10px;
    margin-top: 18px; padding: 10px;
}}
QGroupBox::title {{ subcontrol-origin: margin; left: 6px; padding: 0 6px; color: {MUTED};
    font-weight: 600; }}

QTabWidget::pane {{
    background: {SURFACE}; border: 1px solid {LINE}; border-radius: 10px; top: -1px;
}}
QTabBar::tab {{
    background: transparent; padding: 8px 12px; margin-right: 2px; border-radius: 8px;
    color: {MUTED}; font-weight: 500;
}}
QTabBar::tab:selected {{ background: {ACCENT_SOFT}; color: {ACCENT}; }}
QTabBar::tab:hover:!selected {{ background: #eceff5; }}

QScrollArea {{ border: none; background: {BACKGROUND}; }}
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: #c8cdd8; border-radius: 4px; min-height: 30px; }}
QScrollBar::handle:vertical:hover {{ background: #aab1be; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; width: 0; }}

QListWidget {{
    background: {SURFACE}; border: none; border-right: 1px solid {LINE}; outline: none;
}}
QListWidget::item {{ border-radius: 8px; padding: 6px; margin: 2px 8px; }}
QListWidget::item:hover {{ background: {ACCENT_SOFT}; }}

QStatusBar {{ background: {SURFACE}; border-top: 1px solid {LINE}; color: {MUTED}; }}
QToolTip {{
    background: {INK}; color: white; border: none; padding: 6px 9px; border-radius: 6px;
}}
QSplitter::handle {{ background: {LINE}; width: 1px; }}

QLabel#hint {{ color: {MUTED}; }}
QLabel#warning {{ color: {WARNING}; background: #fff7ed; border: 1px solid #fed7aa;
    border-radius: 8px; padding: 8px; }}
QFrame#card {{ background: {SURFACE}; border: 1px solid {LINE}; border-radius: 14px; }}
QFrame#floating {{ background: {SURFACE}; border: 1px solid {LINE}; border-radius: 12px; }}
"""


def apply_light_theme(app: QApplication) -> None:
    """Use Qt's Fusion style with a light palette, a roomier font and the stylesheet."""
    app.setStyle("Fusion")
    palette = QPalette()
    colours = {
        QPalette.ColorRole.Window: BACKGROUND,
        QPalette.ColorRole.WindowText: INK,
        QPalette.ColorRole.Base: SURFACE,
        QPalette.ColorRole.AlternateBase: "#eef0f3",
        QPalette.ColorRole.Text: INK,
        QPalette.ColorRole.Button: "#eef0f3",
        QPalette.ColorRole.ButtonText: INK,
        QPalette.ColorRole.Highlight: ACCENT,
        QPalette.ColorRole.HighlightedText: "#ffffff",
        QPalette.ColorRole.ToolTipBase: INK,
        QPalette.ColorRole.ToolTipText: "#ffffff",
        QPalette.ColorRole.PlaceholderText: "#8a8f98",
    }
    for role, colour in colours.items():
        palette.setColor(role, QColor(colour))
    for role in (QPalette.ColorRole.Text, QPalette.ColorRole.ButtonText):
        palette.setColor(QPalette.ColorGroup.Disabled, role, QColor("#9aa0a8"))
    app.setPalette(palette)
    font = QFont(app.font())
    font.setPointSizeF(max(font.pointSizeF(), 10.5))
    app.setFont(font)
    app.setStyleSheet(STYLESHEET)
