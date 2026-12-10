"""The "Whole numbers only" option: rounding, labels, panel and files."""

import copy

import pytest
from PySide6.QtWidgets import QCheckBox, QLineEdit

from geostudio.app import create_application
from geostudio.model.document import Diagram, from_dict, to_dict
from geostudio.model.factory import new_circle, new_quadrilateral, new_triangle
from geostudio.model.formatting import format_angle, format_length
from geostudio.model.geometry import Point, distance
from geostudio.model.shapes import ElementKind, QuadKind, Triangle, TriangleKind
from geostudio.model.whole import make_whole, round_cm, set_whole_numbers
from geostudio.render.layout import layout
from geostudio.render.primitives import Text
from geostudio.render.style import EXAM
from geostudio.ui.main_window import MainWindow


def _whole_cm(shape_lengths: list[float]) -> bool:
    return all(abs(length - round_cm(length)) < 0.1 for length in shape_lengths)


def test_formatting_whole() -> None:
    assert format_length(43.9, ",", True) == "4 cm"
    assert format_length(43.9, ",") == "4,4 cm"
    assert format_angle(70.6, ",", True) == "71°"
    assert format_angle(70.6, ".") == "70.6°"


@pytest.mark.parametrize(
    "kind",
    [TriangleKind.SCALENE, TriangleKind.ISOSCELES, TriangleKind.EQUILATERAL, TriangleKind.RIGHT],
)
def test_a_triangle_gets_whole_sides_and_stays_a_triangle(kind: TriangleKind) -> None:
    triangle = new_triangle("shape1", kind)
    triangle.points = [p * 1.137 for p in triangle.points]  # sizes that are not whole
    set_whole_numbers(triangle, True)
    assert triangle.whole_numbers
    if kind in (TriangleKind.SCALENE, TriangleKind.ISOSCELES, TriangleKind.EQUILATERAL):
        assert _whole_cm(triangle.side_lengths())
    a, b, c = sorted(triangle.side_lengths())
    assert a + b > c


def test_a_rectangle_gets_whole_sides_and_angles() -> None:
    quad = new_quadrilateral("shape1", QuadKind.RECTANGLE)
    quad.points = [p * 1.213 for p in quad.points]
    set_whole_numbers(quad, True)
    assert _whole_cm(quad.side_lengths())
    assert all(abs(quad.angle(i) - 90) < 0.01 for i in range(4))


def test_a_parallelogram_gets_whole_sides_and_angles_where_it_can() -> None:
    quad = new_quadrilateral("shape1", QuadKind.PARALLELOGRAM)
    set_whole_numbers(quad, True)
    assert _whole_cm(quad.side_lengths())
    assert all(abs(quad.angle(i) - round(quad.angle(i))) < 0.1 for i in range(4))


def test_rounding_twice_changes_nothing() -> None:
    quad = new_quadrilateral("shape1", QuadKind.PARALLELOGRAM)
    set_whole_numbers(quad, True)
    once = copy.deepcopy(quad.points)
    make_whole(quad)
    assert quad.points == once


def test_a_circle_gets_a_whole_radius_and_angles() -> None:
    circle = new_circle("shape1", ElementKind.SECTOR)
    circle.radius = 27.3
    circle.elements[0].at = [10.4, 95.6]
    set_whole_numbers(circle, True)
    assert circle.radius == 30.0
    assert circle.elements[0].at == [10.0, 96.0]


def _label_glyphs(diagram: Diagram) -> int:
    return sum(
        len(item.shape.glyphs)
        for item in layout(diagram, EXAM)
        if isinstance(item, Text) and item.key.endswith("/side/0")
    )


def test_computed_labels_are_drawn_whole() -> None:
    triangle = new_triangle("shape1", TriangleKind.SCALENE)
    triangle.points = [Point(0.0, 0.0), Point(43.9, 0.0), Point(10.0, 30.0)]  # side 0: 4,39 cm
    triangle.sides[0].show_value = True
    wide = _label_glyphs(Diagram([triangle]))
    triangle.whole_numbers = True
    narrow = _label_glyphs(Diagram([triangle]))
    assert 0 < narrow < wide  # "4 cm" has fewer marks than "4,4 cm"


def test_the_option_is_saved_and_old_files_still_open() -> None:
    triangle = new_triangle("shape1", TriangleKind.SCALENE)
    triangle.whole_numbers = True
    again = from_dict(to_dict(Diagram([triangle])))
    assert isinstance(again.shapes[0], Triangle) and again.shapes[0].whole_numbers
    data = to_dict(Diagram([new_triangle("shape1", TriangleKind.SCALENE)]))
    del data["shapes"][0]["whole_numbers"]
    assert not from_dict(data).shapes[0].whole_numbers


def test_the_panel_checkbox_rounds_in_one_undoable_step() -> None:
    create_application([])
    window = MainWindow()
    window.show()
    shape = window.editor.add_triangle(TriangleKind.SCALENE)
    assert isinstance(shape, Triangle)
    window.panel.rebuild()
    check = window.panel.findChild(QCheckBox, "whole_numbers")
    assert check is not None and not check.isChecked()
    before = copy.deepcopy(window.editor.diagram.shape(shape.id))
    check.setChecked(True)
    now = window.editor.diagram.shape(shape.id)
    assert isinstance(now, Triangle) and now.whole_numbers
    assert _whole_cm(now.side_lengths())
    window.editor.history.undo()
    assert window.editor.diagram.shape(shape.id) == before
    window.editor.history.redo()
    window.panel.rebuild()
    field = window.panel.findChild(QLineEdit, "length0")
    assert field is not None and "," not in field.text()
    field.setText("4,6")
    field.setModified(True)
    field.editingFinished.emit()
    typed = window.editor.diagram.shape(shape.id)
    assert isinstance(typed, Triangle)
    assert abs(distance(*typed.side_ends(0)) - 50.0) < 0.1  # rounded to 5 cm
    window.confirm_discard = lambda: True  # type: ignore[method-assign]
    window.close()
