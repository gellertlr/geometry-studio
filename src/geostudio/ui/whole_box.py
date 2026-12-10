"""The "Whole numbers only" option at the end of a shape's first panel section."""

from PySide6.QtWidgets import QLabel, QVBoxLayout

from geostudio.model.shapes import Shape
from geostudio.model.whole import set_whole_numbers
from geostudio.ui.editor import Editor
from geostudio.ui.fields import check_box


def add_whole_box(editor: Editor, shape: Shape, layout: QVBoxLayout) -> None:
    """A check box that rounds the shape to whole cm and whole degrees, and keeps it so."""
    shape_id = shape.id
    box = check_box(
        "Whole numbers only",
        shape.whole_numbers,
        lambda on: editor.edit(lambda s: set_whole_numbers(s, on), shape_id),
        "whole_numbers",
    )
    layout.addWidget(box)
    hint = QLabel(
        "Lengths in whole centimetres and angles in whole degrees, where the shape allows."
    )
    hint.setObjectName("hint")
    hint.setWordWrap(True)
    layout.addWidget(hint)
