"""What a new, empty canvas shows: a friendly start instead of a blank page."""

from collections.abc import Callable

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QGridLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from geostudio.ui.icons import icon


class WelcomeCard(QFrame):
    """A card with a few ready-made examples and a way to open a saved diagram."""

    def __init__(
        self,
        examples: list[tuple[str, Callable[[], object]]],
        open_file: Callable[[], object],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("card")
        self.setFixedWidth(540)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(10)
        title = QLabel("<span style='font-size:20pt; font-weight:600'>Let's draw a diagram</span>")
        layout.addWidget(title)
        intro = QLabel(
            "<b>1.</b> Pick a shape from the list on the left.<br>"
            "<b>2.</b> Drag the blue squares to change it, or type exact sizes in the panel "
            "that opens on the right.<br>"
            "<b>3.</b> Press <b>Copy for Word</b>, then paste into your paper."
        )
        intro.setWordWrap(True)
        layout.addWidget(intro)
        layout.addSpacing(6)
        heading = QLabel("Or start from an example")
        heading.setObjectName("hint")
        layout.addWidget(heading)
        grid = QGridLayout()
        grid.setSpacing(8)
        for number, (name, start) in enumerate(examples):
            button = QPushButton(name)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.clicked.connect(lambda _=False, start=start: start())
            grid.addWidget(button, number // 2, number % 2)
        layout.addLayout(grid)
        opener = QPushButton("  Open a saved diagram")
        opener.setIcon(icon("open"))
        opener.clicked.connect(lambda _=False: open_file())
        layout.addWidget(opener)
        self.adjustSize()
