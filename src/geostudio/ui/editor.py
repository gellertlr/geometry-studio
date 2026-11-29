"""State shared by the canvas, gallery and property panel."""

import copy
from collections.abc import Callable
from typing import Any

from PySide6.QtCore import QObject, Signal

from geostudio.model.annotations import Note
from geostudio.model.commands import AddShape, RemoveShape, ReplaceShape, SetPage, UndoStack
from geostudio.model.document import Diagram
from geostudio.model.editing import translate
from geostudio.model.factory import new_triangle, next_letters
from geostudio.model.geometry import Point
from geostudio.model.shapes import Shape, TriangleKind
from geostudio.render.layout import bounds_of, layout
from geostudio.render.style import EXAM


class Editor(QObject):
    """The open diagram, its undo history and the selection."""

    changed = Signal()
    selection_changed = Signal()
    message = Signal(str)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.diagram = Diagram()
        self.history = UndoStack(self.diagram)
        self.history.listeners.append(self._after_change)
        self.style = EXAM
        self._selected: str | None = None

    @property
    def selected(self) -> Shape | None:
        """The selected shape, if any."""
        if self._selected is None:
            return None
        return self.diagram.shape(self._selected)

    def select(self, shape_id: str | None) -> None:
        """Select a shape, or nothing."""
        if shape_id != self._selected:
            self._selected = shape_id
            self.selection_changed.emit()

    def edit(
        self,
        change: Callable[[Any], None],
        shape_id: str | None = None,
        merge_key: str = "",
    ) -> bool:
        """Apply `change` to a copy of a shape and record it as one undoable step.

        Returns False, and reports why, if the change is not possible.
        """
        target = shape_id or self._selected
        if target is None or all(shape.id != target for shape in self.diagram.shapes):
            return False
        before = self.diagram.shape(target)
        after = copy.deepcopy(before)
        try:
            change(after)
        except ValueError as error:
            self.message.emit(str(error))
            self.changed.emit()  # let input fields show the real values again
            return False
        if after != before:
            self.history.push(ReplaceShape(before, after, merge_key))
        return True

    def add_shape(self, make: Callable[[str, set[str]], Shape]) -> Shape:
        """Add a shape to the right of what is already drawn, and select it.

        `make` receives a free id and the point letters already in use.
        """
        shape = make(self.diagram.new_id(), self.diagram.used_labels())
        if self.diagram.shapes:
            width = self.style.line_width
            existing = bounds_of(layout(self.diagram, self.style), width)
            own = bounds_of(layout(Diagram([shape]), self.style), width)
            # Line the new shape up with the bottom of what is there.
            translate(shape, Point(existing.right + 8 - own.left, existing.bottom - own.bottom))
        self.history.push(AddShape(shape))
        self.select(shape.id)
        return self.diagram.shape(shape.id)

    def add_triangle(self, kind: TriangleKind) -> Shape:
        """Add a new triangle."""
        return self.add_shape(
            lambda shape_id, used: new_triangle(shape_id, kind, next_letters(used, 3))
        )

    def delete_selected(self) -> None:
        """Remove the selected shape."""
        if self._selected is not None:
            self.history.push(RemoveShape(self.diagram, self._selected))

    def set_page(self, notes: list[Note], decimal_separator: str) -> None:
        """Change the notes and decimal separator."""
        if notes != self.diagram.notes or decimal_separator != self.diagram.decimal_separator:
            self.history.push(SetPage(self.diagram, notes, decimal_separator))

    def _after_change(self) -> None:
        if self._selected not in {shape.id for shape in self.diagram.shapes}:
            self.select(None)
        self.changed.emit()
