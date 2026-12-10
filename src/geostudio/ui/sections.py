"""A section of the property panel that opens and closes, with a plain-language heading."""

from collections.abc import Callable

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QPushButton, QSizePolicy, QVBoxLayout, QWidget

from geostudio.i18n import tr


class Section(QFrame):
    """A heading button above a body that is shown only while the section is open."""

    def __init__(
        self,
        title: str,
        opened: bool,
        on_toggle: Callable[[bool], None],
        parent: QWidget | None = None,
        tone: str = "",
    ) -> None:
        super().__init__(parent)
        self.setObjectName("card")
        if tone:
            self.setProperty("tone", tone)  # the theme draws a coloured edge for it
        self.title = tr(title)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 8)
        layout.setSpacing(0)
        self.header = QPushButton()
        self.header.setObjectName("section_header")
        self.header.setCheckable(True)
        self.header.setChecked(opened)
        self.header.setFlat(True)
        self.header.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.header.setCursor(Qt.CursorShape.PointingHandCursor)
        layout.addWidget(self.header)
        self.body = QWidget()
        self.body_layout = QVBoxLayout(self.body)
        self.body_layout.setContentsMargins(10, 4, 10, 4)
        layout.addWidget(self.body)
        self.header.toggled.connect(self._toggled)
        self.header.toggled.connect(on_toggle)
        self._toggled(opened)

    def _toggled(self, opened: bool) -> None:
        self.body.setVisible(opened)
        arrow = "▾" if opened else "▸"
        self.header.setText(f"{arrow}  {self.title}")
