"""Undoable edits. Every change to a diagram goes through an `UndoStack`."""

import copy
from collections.abc import Callable
from typing import Protocol

from geostudio.model.annotations import Note
from geostudio.model.document import Diagram
from geostudio.model.shapes import Shape


class Command(Protocol):
    """One reversible change."""

    def apply(self, diagram: Diagram) -> None:
        """Make the change."""

    def revert(self, diagram: Diagram) -> None:
        """Undo it."""


class AddShape:
    """Put a new shape on the canvas."""

    def __init__(self, shape: Shape) -> None:
        self.shape = copy.deepcopy(shape)

    def apply(self, diagram: Diagram) -> None:
        diagram.shapes.append(copy.deepcopy(self.shape))

    def revert(self, diagram: Diagram) -> None:
        diagram.shapes.remove(diagram.shape(self.shape.id))


class RemoveShape:
    """Delete a shape, remembering where it was in the drawing order."""

    def __init__(self, diagram: Diagram, shape_id: str) -> None:
        shape = diagram.shape(shape_id)
        self.index = diagram.shapes.index(shape)
        self.shape = copy.deepcopy(shape)

    def apply(self, diagram: Diagram) -> None:
        del diagram.shapes[self.index]

    def revert(self, diagram: Diagram) -> None:
        diagram.shapes.insert(self.index, copy.deepcopy(self.shape))


class ReplaceShape:
    """Swap a shape for an edited copy of itself.

    Consecutive commands with the same non-empty `merge_key` undo as one step.
    """

    def __init__(self, before: Shape, after: Shape, merge_key: str = "") -> None:
        self.before = copy.deepcopy(before)
        self.after = copy.deepcopy(after)
        self.merge_key = merge_key

    def apply(self, diagram: Diagram) -> None:
        self._put(diagram, self.after)

    def revert(self, diagram: Diagram) -> None:
        self._put(diagram, self.before)

    @staticmethod
    def _put(diagram: Diagram, shape: Shape) -> None:
        index = diagram.shapes.index(diagram.shape(shape.id))
        diagram.shapes[index] = copy.deepcopy(shape)


class SetPage:
    """Change the notes and the decimal separator."""

    def __init__(self, diagram: Diagram, notes: list[Note], decimal_separator: str) -> None:
        self.before = (copy.deepcopy(diagram.notes), diagram.decimal_separator)
        self.after = (copy.deepcopy(notes), decimal_separator)

    def apply(self, diagram: Diagram) -> None:
        diagram.notes, diagram.decimal_separator = copy.deepcopy(self.after)

    def revert(self, diagram: Diagram) -> None:
        diagram.notes, diagram.decimal_separator = copy.deepcopy(self.before)


class Batch:
    """Several commands that undo and redo together."""

    def __init__(self, commands: list[Command]) -> None:
        self.commands = commands

    def apply(self, diagram: Diagram) -> None:
        for command in self.commands:
            command.apply(diagram)

    def revert(self, diagram: Diagram) -> None:
        for command in reversed(self.commands):
            command.revert(diagram)


class UndoStack:
    """Unlimited undo and redo for one diagram."""

    def __init__(self, diagram: Diagram) -> None:
        self.diagram = diagram
        self._done: list[Command] = []
        self._undone: list[Command] = []
        self.listeners: list[Callable[[], None]] = []
        self._saved: Command | None = None  # last command when the file was saved

    @property
    def is_clean(self) -> bool:
        """Whether the diagram is exactly as it was when `mark_clean` was last called."""
        return (self._done[-1] if self._done else None) is self._saved

    def mark_clean(self) -> None:
        """Remember this state as the saved one. Later edits never merge into it."""
        self._saved = self._done[-1] if self._done else None

    def reset(self, diagram: Diagram) -> None:
        """Start over with another diagram, forgetting all history."""
        self.diagram = diagram
        self._done.clear()
        self._undone.clear()
        self._saved = None
        self._notify()

    @property
    def can_undo(self) -> bool:
        """Whether there is anything to undo."""
        return bool(self._done)

    @property
    def can_redo(self) -> bool:
        """Whether there is anything to redo."""
        return bool(self._undone)

    def push(self, command: Command) -> None:
        """Apply a command and record it."""
        command.apply(self.diagram)
        last = self._done[-1] if self._done else None
        if (
            isinstance(command, ReplaceShape)
            and isinstance(last, ReplaceShape)
            and command.merge_key
            and command.merge_key == last.merge_key
            and not self._undone
            and last is not self._saved
        ):
            last.after = command.after
        else:
            self._done.append(command)
        self._undone.clear()
        self._notify()

    def undo(self) -> None:
        """Reverse the latest command."""
        if self._done:
            command = self._done.pop()
            command.revert(self.diagram)
            self._undone.append(command)
            self._notify()

    def redo(self) -> None:
        """Repeat the latest undone command."""
        if self._undone:
            command = self._undone.pop()
            command.apply(self.diagram)
            self._done.append(command)
            self._notify()

    def _notify(self) -> None:
        for listener in self.listeners:
            listener()
