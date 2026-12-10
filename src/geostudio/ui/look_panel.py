"""The "Look of this shape" section: line, colour and size overrides for one shape."""

from collections.abc import Callable
from typing import Any

from PySide6.QtWidgets import QFormLayout, QLabel, QPushButton, QVBoxLayout

from geostudio.model.formatting import format_number
from geostudio.model.shapes import Polygon, Shape
from geostudio.render.style import Style
from geostudio.ui.colour_button import ColourButton
from geostudio.ui.editor import Editor
from geostudio.ui.fields import ShapeFields, read_number, text_field

# (key in the shape's `look`, title, smallest and largest sensible value)
NUMBERS = (
    ("line_width", "Line thickness (mm)", 0.1, 2.0),
    ("font_size_pt", "Text size (pt)", 6.0, 36.0),
    ("arc_radius", "Angle arc size (mm)", 2.0, 20.0),
    ("tick_length", "Equal-side mark length (mm)", 1.0, 8.0),
)


def set_look(shape: Any, key: str, value: float | str | None) -> None:
    """Set one override, or remove it when `value` is None."""
    if value is None:
        shape.look.pop(key, None)
    else:
        shape.look[key] = value


class LookFields(ShapeFields):
    """Fields for the overrides. An empty box means "same as the rest of the diagram"."""

    def __init__(self, editor: Editor, shape: Shape | Polygon, base: Style) -> None:
        super().__init__(editor, shape)
        self.look: dict[str, Any] = dict(shape.look)
        self.base = base

    def build(self, layout: QVBoxLayout) -> None:
        """Add the rows to `layout`."""
        note = QLabel("Leave a box empty to use the same look as the rest of the diagram.")
        note.setObjectName("hint")
        note.setWordWrap(True)
        layout.addWidget(note)
        form = QFormLayout()
        for key, title, low, high in NUMBERS:
            shown = format_number(self.look[key], 2, self.separator) if key in self.look else ""
            field = text_field(shown, self._number(key, low, high), f"look_{key}")
            field.setPlaceholderText(format_number(getattr(self.base, key), 2, self.separator))
            form.addRow(title, field)
        layout.addLayout(form)
        before = str(self.look.get("colour", self.base.colour))
        colour = ColourButton(before)
        colour.setObjectName("look_colour")

        def picked() -> None:
            if colour.colour != before:  # not when the colour window was cancelled
                self.edit(lambda s: set_look(s, "colour", colour.colour))

        colour.clicked.connect(lambda _=False: picked())
        form.addRow("Colour", colour)
        reset = QPushButton("Back to the diagram's look")
        reset.setObjectName("look_reset")
        reset.setEnabled(bool(self.look))
        reset.clicked.connect(lambda _=False: self.edit(lambda s: s.look.clear()))
        layout.addWidget(reset)

    def _number(self, key: str, low: float, high: float) -> Callable[[str], None]:
        def apply(text: str) -> None:
            if not text.strip():
                self.edit(lambda s: set_look(s, key, None))
                return

            def change(s: Any) -> None:
                value = read_number(text)
                if not low <= value <= high:
                    shown = f"{format_number(low, 2, self.separator)} and "
                    shown += format_number(high, 2, self.separator)
                    raise ValueError(f"Choose a value between {shown}.")
                set_look(s, key, value)

            self.edit(change)

        return apply
