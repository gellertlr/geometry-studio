"""Light and dark themes with one calm teal-blue accent, the same on every desktop."""

from dataclasses import dataclass

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont, QPalette
from PySide6.QtWidgets import QApplication


@dataclass(frozen=True)
class Colours:
    """Every colour the interface uses."""

    background: str
    surface: str
    ink: str
    muted: str
    line: str
    border: str
    accent: str
    accent_hover: str
    accent_soft: str
    accent_edge: str
    pressed: str
    on_accent: str
    tab_hover: str
    scroll: str
    scroll_hover: str
    disabled: str
    warning: str
    warning_bg: str
    warning_edge: str
    danger: str
    violet: str
    amber: str
    green: str
    rose: str
    paper: str = "#ffffff"  # the drawing area stays white: it stands for the printed page
    grid: str = "#eef1f6"
    grid_strong: str = "#d5dde8"

    def tone(self, name: str) -> str:
        """A named accent colour: teal (the main accent), violet, amber, green or rose."""
        return {
            "teal": self.accent,
            "violet": self.violet,
            "amber": self.amber,
            "green": self.green,
            "rose": self.rose,
        }.get(name, self.ink)


LIGHT = Colours(
    background="#f4f6f8",
    surface="#ffffff",
    ink="#1f2933",
    muted="#667280",
    line="#e2e6ea",
    border="#cdd3d9",
    accent="#46809f",
    accent_hover="#386c89",
    accent_soft="#e6f0f6",
    accent_edge="#a9cadd",
    pressed="#d3e5ef",
    on_accent="#ffffff",
    tab_hover="#eceff2",
    scroll="#c8cdd3",
    scroll_hover="#a9b0b8",
    disabled="#b0b7be",
    warning="#9a5b13",
    warning_bg="#fdf6ea",
    warning_edge="#ecd2a4",
    danger="#b3382c",
    violet="#7b66c2",
    amber="#c27a1c",
    green="#3f8f63",
    rose="#c4577a",
)

DARK = Colours(
    background="#15181c",
    surface="#1e2227",
    ink="#e6e9ec",
    muted="#98a2ac",
    line="#2d333a",
    border="#3a424a",
    accent="#6fb1d6",
    accent_hover="#8cc2e2",
    accent_soft="#25333d",
    accent_edge="#3f6a82",
    pressed="#2d4352",
    on_accent="#0f1d27",
    tab_hover="#272d33",
    scroll="#3a424a",
    scroll_hover="#55606b",
    disabled="#5b646d",
    warning="#e0b070",
    warning_bg="#2b2418",
    warning_edge="#5a4524",
    danger="#ef8a80",
    violet="#a999e8",
    amber="#e3a553",
    green="#6cc491",
    rose="#e88fab",
)

MODES = ("auto", "light", "dark")
_current = LIGHT


def current() -> Colours:
    """The colours in use right now."""
    return _current


def stylesheet(p: Colours) -> str:
    """The Qt style sheet for a set of colours."""
    return f"""
QWidget {{ color: {p.ink}; }}
QMainWindow, QDialog {{ background: {p.background}; }}
QMenuBar {{ background: {p.surface}; padding: 2px 6px; border-bottom: 1px solid {p.line}; }}
QMenuBar::item {{ padding: 5px 10px; border-radius: 6px; background: transparent; }}
QMenuBar::item:selected {{ background: {p.accent_soft}; }}
QMenu {{ background: {p.surface}; border: 1px solid {p.line}; padding: 6px; border-radius: 8px; }}
QMenu::item {{ padding: 7px 26px 7px 14px; border-radius: 6px; }}
QMenu::item:selected {{ background: {p.accent_soft}; color: {p.ink}; }}
QMenu::separator {{ height: 1px; background: {p.line}; margin: 5px 8px; }}

QToolBar {{
    background: {p.surface}; border: none; border-bottom: 1px solid {p.line};
    padding: 8px 10px; spacing: 4px;
}}
QToolBar::separator {{ width: 1px; background: {p.line}; margin: 6px 8px; }}
QToolButton {{
    border: none; border-radius: 8px; padding: 6px 10px; font-weight: 500;
    background: transparent;
}}
QToolButton:hover {{ background: {p.accent_soft}; }}
QToolButton:pressed {{ background: {p.pressed}; }}
QToolButton:checked {{ background: {p.accent_soft}; color: {p.accent}; }}
QToolButton:disabled {{ color: {p.disabled}; }}
QToolButton#primary {{ background: {p.accent}; color: {p.on_accent}; }}
QToolButton#primary:hover {{ background: {p.accent_hover}; }}
QToolButton::menu-indicator {{ image: none; }}

QPushButton {{
    background: {p.surface}; border: 1px solid {p.border}; border-radius: 8px; padding: 7px 14px;
}}
QPushButton:hover {{ background: {p.accent_soft}; border-color: {p.accent_edge}; }}
QPushButton:pressed {{ background: {p.pressed}; }}
QPushButton:disabled {{ color: {p.disabled}; }}
QPushButton#primary {{ background: {p.accent}; color: {p.on_accent}; border-color: {p.accent}; }}
QPushButton#primary:hover {{ background: {p.accent_hover}; }}
QPushButton#danger {{ color: {p.danger}; }}

QLineEdit, QDoubleSpinBox, QSpinBox, QComboBox {{
    background: {p.surface}; border: 1px solid {p.border}; border-radius: 8px; padding: 6px 9px;
    min-height: 20px; selection-background-color: {p.accent};
}}
QLineEdit:focus, QDoubleSpinBox:focus, QSpinBox:focus, QComboBox:focus {{
    border: 2px solid {p.accent}; padding: 5px 8px;
}}
QSpinBox::up-button, QSpinBox::down-button,
QDoubleSpinBox::up-button, QDoubleSpinBox::down-button {{ width: 0; border: none; }}
QComboBox {{ combobox-popup: 1; }}
QComboBox::drop-down {{ border: none; width: 22px; }}
QComboBox QAbstractItemView {{
    background: {p.surface}; border: 1px solid {p.line};
    selection-background-color: {p.accent_soft};
    selection-color: {p.ink}; padding: 0; outline: none;
}}
QComboBox QAbstractItemView::item {{ min-height: 26px; padding: 0 8px; }}
QCheckBox {{ spacing: 8px; padding: 3px 0; }}
QCheckBox::indicator {{
    width: 18px; height: 18px; border-radius: 5px; border: 1.5px solid {p.scroll_hover};
    background: {p.surface};
}}
QCheckBox::indicator:checked {{ background: {p.accent}; border-color: {p.accent}; }}

QGroupBox {{
    background: {p.surface}; border: 1px solid {p.line}; border-radius: 10px;
    margin-top: 18px; padding: 10px;
}}
QGroupBox::title {{ subcontrol-origin: margin; left: 6px; padding: 0 6px; color: {p.muted};
    font-weight: 600; }}

QTabWidget::pane {{
    background: {p.surface}; border: 1px solid {p.line}; border-radius: 10px; top: -1px;
}}
QTabBar::tab {{
    background: transparent; padding: 8px 12px; margin-right: 2px; border-radius: 8px;
    color: {p.muted}; font-weight: 500;
}}
QTabBar::tab:selected {{ background: {p.accent_soft}; color: {p.accent}; }}
QTabBar::tab:hover:!selected {{ background: {p.tab_hover}; }}

QScrollArea {{ border: none; background: {p.background}; }}
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: {p.scroll}; border-radius: 4px; min-height: 30px; }}
QScrollBar::handle:vertical:hover {{ background: {p.scroll_hover}; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; width: 0; }}

QListWidget {{
    background: {p.surface}; border: none; border-right: 1px solid {p.line}; outline: none;
}}
QListWidget::item {{ border-radius: 8px; padding: 6px; margin: 2px 8px; }}
QListWidget::item:hover {{ background: {p.accent_soft}; }}

QStatusBar {{ background: {p.surface}; border-top: 1px solid {p.line}; color: {p.muted}; }}
QToolTip {{
    background: {p.ink}; color: {p.background}; border: none; padding: 6px 9px; border-radius: 6px;
}}
QSplitter::handle {{ background: {p.line}; width: 1px; }}

QPushButton#section_header {{
    text-align: left; font-weight: 600; font-size: 11pt; padding: 8px 10px;
    border: none; background: transparent;
}}
QPushButton#section_header:hover {{ background: {p.accent_soft}; }}
QPushButton#section_header:checked {{ color: {p.accent}; }}
QLabel#hint {{ color: {p.muted}; }}
QLabel#warning {{
    color: {p.warning}; background: {p.warning_bg}; border: 1px solid {p.warning_edge};
    border-radius: 8px; padding: 8px;
}}
QFrame#card {{ background: {p.surface}; border: 1px solid {p.line}; border-radius: 14px; }}
QFrame#card[tone="teal"] {{ border-left: 4px solid {p.accent}; }}
QFrame#card[tone="violet"] {{ border-left: 4px solid {p.violet}; }}
QFrame#card[tone="green"] {{ border-left: 4px solid {p.green}; }}
QFrame#card[tone="amber"] {{ border-left: 4px solid {p.amber}; }}
QFrame#card[tone="rose"] {{ border-left: 4px solid {p.rose}; }}
QFrame#floating {{ background: {p.surface}; border: 1px solid {p.line}; border-radius: 12px; }}
"""


def _wants_dark(app: QApplication) -> bool:
    """Whether the desktop is set to a dark scheme."""
    return app.styleHints().colorScheme() == Qt.ColorScheme.Dark


def apply_theme(app: QApplication, mode: str = "auto") -> Colours:
    """Use Fusion with the light or dark colours ("auto" follows the desktop)."""
    global _current
    dark = _wants_dark(app) if mode == "auto" else mode == "dark"
    p = DARK if dark else LIGHT
    _current = p
    app.setStyle("Fusion")
    palette = QPalette()
    colours = {
        QPalette.ColorRole.Window: p.background,
        QPalette.ColorRole.WindowText: p.ink,
        QPalette.ColorRole.Base: p.surface,
        QPalette.ColorRole.AlternateBase: p.tab_hover,
        QPalette.ColorRole.Text: p.ink,
        QPalette.ColorRole.Button: p.surface,
        QPalette.ColorRole.ButtonText: p.ink,
        QPalette.ColorRole.Highlight: p.accent,
        QPalette.ColorRole.HighlightedText: p.on_accent,
        QPalette.ColorRole.ToolTipBase: p.ink,
        QPalette.ColorRole.ToolTipText: p.background,
        QPalette.ColorRole.PlaceholderText: p.muted,
    }
    for role, colour in colours.items():
        palette.setColor(role, QColor(colour))
    for role in (QPalette.ColorRole.Text, QPalette.ColorRole.ButtonText):
        palette.setColor(QPalette.ColorGroup.Disabled, role, QColor(p.disabled))
    app.setPalette(palette)
    font = QFont(app.font())
    font.setPointSizeF(max(font.pointSizeF(), 10.5))
    app.setFont(font)
    app.setStyleSheet(stylesheet(p))
    for widget in app.allWidgets():
        widget.update()
    return p


def apply_light_theme(app: QApplication) -> None:
    """Kept for callers that only want the light theme."""
    apply_theme(app, "light")
