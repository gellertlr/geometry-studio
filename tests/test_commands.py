import copy

from samples import polygon

from geostudio.model.annotations import Note
from geostudio.model.commands import AddShape, RemoveShape, ReplaceShape, SetPage, UndoStack
from geostudio.model.document import Diagram
from geostudio.model.editing import translate
from geostudio.model.factory import new_triangle
from geostudio.model.geometry import Point


def test_every_command_undoes_and_redoes() -> None:
    diagram = Diagram()
    stack = UndoStack(diagram)
    states = [copy.deepcopy(diagram)]

    stack.push(AddShape(new_triangle("a")))
    states.append(copy.deepcopy(diagram))
    stack.push(AddShape(new_triangle("b")))
    states.append(copy.deepcopy(diagram))
    edited = copy.deepcopy(diagram.shape("a"))
    translate(edited, Point(5, 0))
    stack.push(ReplaceShape(diagram.shape("a"), edited))
    states.append(copy.deepcopy(diagram))
    stack.push(RemoveShape(diagram, "a"))
    states.append(copy.deepcopy(diagram))
    stack.push(SetPage(diagram, [Note("hello")], "."))
    states.append(copy.deepcopy(diagram))

    for expected in reversed(states[:-1]):
        stack.undo()
        assert diagram == expected
    assert not stack.can_undo
    stack.undo()
    for expected in states[1:]:
        stack.redo()
        assert diagram == expected
    assert not stack.can_redo
    stack.redo()


def test_nudges_merge_into_one_step_and_new_edits_drop_redo() -> None:
    diagram = Diagram()
    stack = UndoStack(diagram)
    stack.push(AddShape(new_triangle("a")))
    start = copy.deepcopy(diagram)
    for _ in range(3):
        moved = copy.deepcopy(diagram.shape("a"))
        translate(moved, Point(1, 0))
        stack.push(ReplaceShape(diagram.shape("a"), moved, merge_key="nudge:a"))
    stack.undo()
    assert diagram == start
    stack.push(SetPage(diagram, [Note("n")], ","))
    assert not stack.can_redo


def test_history_is_not_changed_by_later_mutation() -> None:
    diagram = Diagram()
    stack = UndoStack(diagram)
    stack.push(AddShape(new_triangle("a")))
    polygon(diagram, "a").vertices[0].label = "Z"
    stack.undo()
    stack.redo()
    assert polygon(diagram, "a").vertices[0].label == "A"
