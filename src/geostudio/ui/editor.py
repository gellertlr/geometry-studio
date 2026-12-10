"""State shared by the canvas, gallery and property panel."""

import contextlib
import copy
from collections.abc import Callable
from pathlib import Path
from typing import Any

from PySide6.QtCore import QObject, Signal

from geostudio.io.project import Project
from geostudio.model.annotations import Note
from geostudio.model.commands import (
    AddShape,
    Batch,
    Command,
    RemoveShape,
    ReplaceShape,
    SetPage,
    UndoStack,
)
from geostudio.model.document import Diagram, point_marks
from geostudio.model.editing import translate
from geostudio.model.factory import new_line, new_triangle, next_letters
from geostudio.model.geometry import Point
from geostudio.model.shapes import LineKind, Polygon, Shape, TriangleKind
from geostudio.model.validation import Issue, check
from geostudio.render.layout import bounds_of, layout
from geostudio.render.style import EXAM, Style


class Editor(QObject):
    """The open diagram, its undo history and the selection."""

    changed = Signal()
    selection_changed = Signal()
    message = Signal(str)
    shape_added = Signal()
    focus_part = Signal(str)  # "angle", "side" or "vertex": what the user clicked

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.diagram = Diagram()
        self.history = UndoStack(self.diagram)
        self.history.listeners.append(self._after_change)
        self.style = EXAM
        self.style_name = "Exam (black & white)"
        self.path: Path | None = None
        self._saved_style = (self.style, self.style_name)
        self._selected: str | None = None

    def detach(self) -> None:
        """Let go of every window that was listening, so a new window can take this editor."""
        for signal in (
            self.changed,
            self.selection_changed,
            self.message,
            self.shape_added,
            self.focus_part,
        ):
            with contextlib.suppress(RuntimeError):  # nothing may be connected
                signal.disconnect()
        self.setParent(None)

    @property
    def dirty(self) -> bool:
        """Whether there is anything not yet saved."""
        return not self.history.is_clean or (self.style, self.style_name) != self._saved_style

    def issues(self) -> list[Issue]:
        """Warnings about the diagram as it stands."""
        return check(self.diagram)

    def project(self) -> Project:
        """The diagram and style, as written to a file."""
        return Project(self.diagram, self.style, self.style_name)

    def mark_saved(self, path: Path) -> None:
        """Record that the current state is on disk at `path`."""
        self.path = path
        self.history.mark_clean()
        self._saved_style = (self.style, self.style_name)
        self.changed.emit()

    def load(self, project: Project, path: Path | None = None) -> None:
        """Replace everything with an opened project (or a template, with no path)."""
        self._selected = None
        self.style, self.style_name = project.style, project.style_name
        self.diagram = project.diagram
        self.history.reset(project.diagram)
        self.path = path
        self._saved_style = (self.style, self.style_name)
        self.selection_changed.emit()
        self.changed.emit()

    def set_style(self, name: str, style: Style) -> None:
        """Change how the diagram is drawn."""
        self.style, self.style_name = style, name
        self.changed.emit()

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

    def edit_diagram(self, change: Callable[[Diagram], None]) -> bool:
        """Apply `change` to a copy of the whole diagram; every shape it alters is one undo step.

        Returns False, and reports why, if the change is not possible.
        """
        after = copy.deepcopy(self.diagram)
        try:
            change(after)
        except ValueError as error:
            self.message.emit(str(error))
            self.changed.emit()
            return False
        commands: list[Command] = [
            ReplaceShape(before, now)
            for before, now in zip(self.diagram.shapes, after.shapes, strict=True)
            if before != now
        ]
        if commands:
            self.history.push(commands[0] if len(commands) == 1 else Batch(commands))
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
        self.shape_added.emit()
        return self.diagram.shape(shape.id)

    def add_triangle(self, kind: TriangleKind) -> Shape:
        """Add a new triangle."""
        return self.add_shape(
            lambda shape_id, used: new_triangle(shape_id, kind, next_letters(used, 3))
        )

    def duplicate_selected(self) -> Shape | None:
        """Copy the selected shape to its right. Lettered points get a prime: A becomes A'."""
        shape = self.selected
        if shape is None:
            return None
        copy_of = copy.deepcopy(shape)
        copy_of.id = self.diagram.new_id()
        for mark in point_marks(copy_of):
            if mark.label and not mark.label.endswith("'"):
                mark.label += "'"
        width = self.style.line_width
        own = bounds_of(layout(Diagram([copy_of]), self.style), width)
        existing = bounds_of(layout(self.diagram, self.style), width)
        translate(copy_of, Point(existing.right + 8 - own.left, 0.0))
        self.history.push(AddShape(copy_of))
        self.select(copy_of.id)
        return self.diagram.shape(copy_of.id)

    def add_parallel_through(self, shape_id: str, side: int) -> Shape | None:
        """Add a line through the vertex opposite `side`, parallel to that side.

        Only triangles have a vertex opposite a side. Both lines get a single arrow mark.
        """
        shape = self.diagram.shape(shape_id)
        if not isinstance(shape, Polygon) or shape.count != 3:
            return None
        start, end = shape.side_ends(side)
        through = shape.points[(side + 2) % 3]
        along = end - start
        line = new_line(self.diagram.new_id(), LineKind.SEGMENT, self.diagram.used_labels())
        # Longer on one side, so the arrow mark at the middle is clear of the vertex.
        line.start, line.end = through - along * 0.35, through + along * 1.05
        line.ends[0].label = line.ends[1].label = ""
        line.ends[0].dot = line.ends[1].dot = False
        line.mark.arrows = 1
        self.history.push(AddShape(line))
        self.edit(lambda s: setattr(s.sides[side], "arrows", 1), shape_id)
        self.select(line.id)
        return self.diagram.shape(line.id)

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
