"""Dialog for adjusting the drawing style and saving it as a preset."""

from dataclasses import replace

from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (
    QColorDialog,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from geostudio.render.style import Style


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


def _spin(value: float, low: float, high: float, step: float, unit: str) -> QDoubleSpinBox:
    box = QDoubleSpinBox()
    box.setRange(low, high)
    box.setSingleStep(step)
    box.setDecimals(2)
    box.setSuffix(unit)
    box.setValue(value)
    box.lineEdit().setTextMargins(5, 0, 0, 0)  # keep the number off the edge
    return box


class StyleDialog(QDialog):
    """Edits a copy of a style; `chosen()` gives the result."""

    def __init__(self, style: Style, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("How the diagram is drawn")
        self.setMinimumWidth(400)
        self._base = style
        self.line_width = _spin(style.line_width, 0.1, 2.0, 0.05, " mm")
        self.font_size = _spin(style.font_size_pt, 6, 36, 0.5, " pt")
        self.arc_radius = _spin(style.arc_radius, 2, 20, 0.5, " mm")
        self.tick_length = _spin(style.tick_length, 1, 8, 0.2, " mm")
        self.dash_on = _spin(style.dash[0], 0.5, 10, 0.2, " mm")
        self.dash_off = _spin(style.dash[1], 0.5, 10, 0.2, " mm")
        self.colour = ColourButton(style.colour)
        self.fill = ColourButton(style.fill)
        form = QFormLayout()
        form.addRow("Line thickness", self.line_width)
        form.addRow("Line colour", self.colour)
        form.addRow("Shading colour", self.fill)
        form.addRow("Text size", self.font_size)
        form.addRow("Angle arc size", self.arc_radius)
        form.addRow("Equal-side mark length", self.tick_length)
        form.addRow("Dash length", self.dash_on)
        form.addRow("Gap between dashes", self.dash_off)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        note = QLabel(
            "These settings apply to the whole diagram. To change just one shape, use "
            "“Look of this shape” in its panel."
        )
        note.setObjectName("hint")
        note.setWordWrap(True)
        layout.addWidget(note)
        layout.addLayout(form)
        layout.addWidget(buttons)

    def chosen(self) -> Style:
        """The style as now set."""
        return replace(
            self._base,
            line_width=self.line_width.value(),
            colour=self.colour.colour,
            fill=self.fill.colour,
            font_size_pt=self.font_size.value(),
            arc_radius=self.arc_radius.value(),
            tick_length=self.tick_length.value(),
            dash=(self.dash_on.value(), self.dash_off.value()),
        )
