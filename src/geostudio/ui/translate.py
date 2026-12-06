"""Translates the text of a whole tree of widgets in one pass.

The widgets are built with English text. After building (or rebuilding) part of the window,
`translate_tree` replaces every visible text with the chosen language's version, so the many
labels do not each need to be wrapped in `tr`.
"""

from collections.abc import Callable

from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QAbstractButton,
    QComboBox,
    QGroupBox,
    QLabel,
    QLineEdit,
    QListWidget,
    QMenu,
    QWidget,
)

from geostudio.i18n import language, tr

Convert = Callable[[str], str]


def apply_to_tree(root: QWidget, convert: Convert) -> None:
    """Replace every text in `root` and its children with `convert(text)`."""
    for widget in [root, *root.findChildren(QWidget)]:
        _widget(widget, convert)
    for action in root.findChildren(QAction):
        _action(action, convert)


def translate_tree(root: QWidget) -> None:
    """Show `root` in the language in use. Does nothing for English."""
    if language() != "en":
        apply_to_tree(root, tr)


def _set(current: str, convert: Convert, setter: Callable[[str], None]) -> None:
    if current:
        changed = convert(current)
        if changed != current:
            setter(changed)


def _widget(widget: QWidget, convert: Convert) -> None:
    _set(widget.windowTitle(), convert, widget.setWindowTitle)
    _set(widget.toolTip(), convert, widget.setToolTip)
    if (
        isinstance(widget, QLabel)
        and widget.pixmap().isNull()
        or isinstance(widget, QAbstractButton)
    ):
        _set(widget.text(), convert, widget.setText)
    elif isinstance(widget, QGroupBox):
        _set(widget.title(), convert, widget.setTitle)
    elif isinstance(widget, QLineEdit):
        _set(widget.placeholderText(), convert, widget.setPlaceholderText)
    elif isinstance(widget, QComboBox):
        for index in range(widget.count()):
            text = widget.itemText(index)
            changed = convert(text)
            if changed != text:
                widget.setItemText(index, changed)
    elif isinstance(widget, QListWidget):
        for row in range(widget.count()):
            item = widget.item(row)
            _set(item.text(), convert, item.setText)
    elif isinstance(widget, QMenu):
        _set(widget.title(), convert, widget.setTitle)


def _action(action: QAction, convert: Convert) -> None:
    _set(action.text(), convert, action.setText)
    _set(action.toolTip(), convert, action.setToolTip)
