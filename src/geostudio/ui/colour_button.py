"""A button that shows a colour and lets the user pick another."""

from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import QColorDialog, QPushButton, QWidget


class ColourButton(QPushButton):
    """A button that shows a colour and asks for another when clicked."""

    def __init__(self, colour: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.colour = colour
        self.clicked.connect(self._choose)
        self._show()

    def _show(self) -> None:
        self.setText(self.colour)
        swatch = QPixmap(20, 20)
        swatch.fill(QColor("#8a8f98"))  # a thin grey frame round the colour
        painter = QPainter(swatch)
        painter.fillRect(1, 1, 18, 18, QColor(self.colour))
        painter.end()
        self.setIcon(QIcon(swatch))

    def _choose(self) -> None:
        picked = QColorDialog.getColor(QColor(self.colour), self)
        if picked.isValid():
            self.colour = picked.name()
            self._show()
