"""A small bar that floats under the selected shape with the things people do most."""

from collections.abc import Callable

from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QToolButton, QWidget

from geostudio.ui.icons import icon


class ShapeBar(QFrame):
    """Duplicate, flip, turn and delete, right where the user is looking."""

    def __init__(
        self,
        duplicate: Callable[[], object],
        flip: Callable[[], object],
        turn: Callable[[], object],
        delete: Callable[[], object],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("floating")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(6, 4, 6, 4)
        layout.setSpacing(2)
        for name, tip, slot in (
            ("duplicate", "Copy this shape (Ctrl+D)", duplicate),
            ("flip", "Flip left to right", flip),
            ("rotate", "Turn a little (or drag the round handle)", turn),
            ("trash", "Delete this shape (Delete key)", delete),
        ):
            button = QToolButton()
            button.setIcon(icon(name))
            button.setIconSize(QSize(20, 20))
            button.setToolTip(tip)
            button.setObjectName(name)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.clicked.connect(lambda _=False, slot=slot: slot())
            layout.addWidget(button)
        self.adjustSize()
