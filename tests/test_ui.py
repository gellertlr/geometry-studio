"""Drive the editor the way a user would, with a headless Qt."""

import copy
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from PySide6.QtCore import QEvent, QObject, QPointF, Qt
from PySide6.QtGui import QKeyEvent, QMouseEvent
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QLabel,
    QLineEdit,
    QPushButton,
    QSpinBox,
)
from samples import SAMPLES

from geostudio.app import create_application
from geostudio.io.export import ExportOptions, Format
from geostudio.model.annotations import ConstructionKind, Note
from geostudio.model.document import Diagram
from geostudio.model.editing import rotate
from geostudio.model.geometry import Point, direction, distance
from geostudio.model.lines import PairKind, pair_indices
from geostudio.model.shapes import ElementKind, TriangleKind
from geostudio.model.whole import set_whole_numbers
from geostudio.render.primitives import Text
from geostudio.render.svg import render
from geostudio.ui.canvas import Target, label_mark
from geostudio.ui.export_dialog import ExportDialog
from geostudio.ui.main_window import MainWindow


@pytest.fixture
def window() -> Iterator[MainWindow]:
    app = create_application([])
    window = MainWindow()
    window.resize(1366, 768)
    window.show()
    app.processEvents()
    yield window
    window.close()


def settle() -> None:
    QApplication.processEvents()
    QApplication.processEvents()


def shapes(window: MainWindow) -> list[Any]:
    return list(window.editor.diagram.shapes)


def shape(window: MainWindow) -> Any:
    selected = window.editor.selected
    assert selected is not None
    return selected


def mouse(window: MainWindow, kind: QEvent.Type, at: QPointF) -> None:
    pressed = Qt.MouseButton.NoButton
    if kind != QEvent.Type.MouseButtonRelease:
        pressed = Qt.MouseButton.LeftButton
    event = QMouseEvent(
        kind,
        at,
        window.canvas.mapToGlobal(at),
        Qt.MouseButton.LeftButton,
        pressed,
        Qt.KeyboardModifier.NoModifier,
    )
    QApplication.sendEvent(window.canvas, event)


def drag(window: MainWindow, start: QPointF, end: QPointF) -> None:
    mouse(window, QEvent.Type.MouseButtonPress, start)
    mouse(window, QEvent.Type.MouseMove, end)
    mouse(window, QEvent.Type.MouseButtonRelease, end)
    settle()


def find[W: QObject](window: MainWindow, widget_class: type[W], name: str) -> W:
    widget = window.panel.findChild(widget_class, name)
    assert widget is not None, name
    return widget


def type_into(window: MainWindow, name: str, text: str) -> None:
    field = find(window, QLineEdit, name)
    field.setText(text)
    field.setModified(True)
    field.editingFinished.emit()
    settle()


def add(window: MainWindow, kind: TriangleKind) -> Any:
    window.editor.add_triangle(kind)
    window.canvas.fit()
    settle()
    return shape(window)


def test_gallery_adds_distinctly_labelled_shapes(window: MainWindow) -> None:
    for key in ("Triangles/Scalene", "Triangles/Isosceles"):
        window.gallery.itemClicked.emit(window.gallery.entry(key))
    first, second = shapes(window)
    assert [m.label for m in second.vertices] == ["D", "E", "F"]
    assert min(p.x for p in second.points) > max(p.x for p in first.points)


def test_dragging_a_vertex_keeps_the_constraint_and_is_one_undo_step(window: MainWindow) -> None:
    before = add(window, TriangleKind.EQUILATERAL)
    start = window.canvas.to_screen(before.points[2])
    drag(window, start, start + QPointF(40, 25))
    after = shape(window)
    assert after.points != before.points
    assert after.side_lengths() == pytest.approx([after.side_length(0)] * 3)
    window.undo_action.trigger()
    assert shape(window).points == before.points
    window.redo_action.trigger()
    assert shape(window).points == after.points


def test_dragging_the_body_moves_and_the_rotate_handle_turns(window: MainWindow) -> None:
    before = add(window, TriangleKind.SCALENE)
    middle = window.canvas.to_screen(
        (before.points[0] + before.points[1] + before.points[2]) * (1 / 3)
    )
    drag(window, middle, middle + QPointF(30, 0))
    moved = shape(window)
    assert moved.points[0].x > before.points[0].x
    assert moved.side_lengths() == pytest.approx(before.side_lengths())
    handle = window.canvas.rotate_handle(moved)
    drag(window, handle, handle + QPointF(60, 20))
    assert shape(window).points != moved.points
    assert shape(window).side_lengths() == pytest.approx(before.side_lengths())


def test_dragging_a_label_nudges_only_the_label(window: MainWindow) -> None:
    before = add(window, TriangleKind.SCALENE)
    assert window.canvas._rendering is not None
    label = next(
        i
        for i in window.canvas._rendering.items
        if isinstance(i, Text) and i.key == "shape1/vertex/0"
    )
    start = window.canvas.to_screen(label.centre + Point(0, 1))
    drag(window, start, start + QPointF(24, -12))
    assert shape(window).points == before.points
    assert shape(window).vertices[0].offset.x == pytest.approx(24 / window.canvas.scale)


def test_clicking_empty_space_deselects(window: MainWindow) -> None:
    add(window, TriangleKind.SCALENE)
    drag(window, QPointF(5, 5), QPointF(5, 5))
    assert window.editor.selected is None


def test_arrow_keys_nudge_and_delete_removes(window: MainWindow) -> None:
    before = add(window, TriangleKind.SCALENE)
    for _ in range(3):
        key = QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Right, Qt.KeyboardModifier.NoModifier)
        QApplication.sendEvent(window.canvas, key)
    assert shape(window).points[0] == before.points[0] + Point(3, 0)
    window.undo_action.trigger()
    assert shape(window).points == before.points
    window.delete_action.trigger()
    assert window.editor.diagram.shapes == []
    assert window.editor.selected is None


def test_typed_values_use_comma_and_refuse_impossible_input(window: MainWindow) -> None:
    add(window, TriangleKind.SCALENE)
    type_into(window, "length1", "7,5")
    assert shape(window).side_length(1) == pytest.approx(75)
    type_into(window, "degrees1", "50°")
    assert shape(window).angle(1) == pytest.approx(50)
    points = shape(window).points
    type_into(window, "length0", "99")
    assert shape(window).points == points
    assert "add up" in window.statusBar().currentMessage()
    type_into(window, "length0", "abc")
    assert "not a number" in window.statusBar().currentMessage()


def test_definition_of_done_isosceles_through_the_panel(window: MainWindow) -> None:
    add(window, TriangleKind.ISOSCELES)
    type_into(window, "angle0_label", "40°")
    type_into(window, "angle1_label", "x")
    type_into(window, "degrees0", "40")
    for name in ("ticks0", "ticks2"):
        find(window, QSpinBox, name).setValue(1)
        settle()
    for name in ("angle0_style", "angle1_style", "angle2_style"):
        find(window, QComboBox, name).activated.emit(1)
        settle()
    t = shape(window)
    assert t.angle(0) == pytest.approx(40)
    assert distance(t.points[0], t.points[1]) == pytest.approx(distance(t.points[0], t.points[2]))
    assert [m.ticks for m in t.sides] == [1, 0, 1]
    assert [m.label for m in t.angles] == ["40°", "x", ""]


def test_type_change_extras_and_warning(window: MainWindow) -> None:
    add(window, TriangleKind.SCALENE)
    kinds = list(TriangleKind)
    find(window, QComboBox, "kind").activated.emit(kinds.index(TriangleKind.RIGHT))
    settle()
    assert shape(window).angle(shape(window).special_vertex) == pytest.approx(90)
    find(window, QComboBox, "special").activated.emit(2)
    settle()
    assert shape(window).angle(2) == pytest.approx(90)
    find(window, QCheckBox, "altitude2").setChecked(True)
    settle()
    type_into(window, "altitude2_foot", "D")
    assert shape(window).constructions[0].kind == ConstructionKind.ALTITUDE
    assert shape(window).constructions[0].foot_label == "D"
    find(window, QCheckBox, "exterior0").setChecked(True)
    settle()
    type_into(window, "exterior0_label", "y")
    assert shape(window).exterior_angles[0].mark.label == "y"


def test_page_settings_live_in_the_settings_pop_up(window: MainWindow) -> None:
    settle()
    window.scale_box.setChecked(True)
    settle()
    window.note_field.setText("Figure 1")
    window.note_field.setModified(True)
    window.note_field.editingFinished.emit()
    assert [n.text for n in window.editor.diagram.notes] == ["Not drawn to scale", "Figure 1"]
    window.separator_box.setCurrentIndex(1)
    window.separator_box.activated.emit(1)
    assert window.editor.diagram.decimal_separator == "."
    window.editor.history.undo()  # the separator change is one undoable step
    assert window.editor.diagram.decimal_separator == ","
    # Opening another diagram shows that diagram's own settings.
    window.new_from_template(lambda: Diagram([], [Note("Hello")], "."))
    assert window.separator_box.currentData() == "."
    assert not window.scale_box.isChecked()
    assert window.note_field.text() == "Hello"


@pytest.mark.parametrize("part", ["vertex", "angle", "side", "body"])
def test_context_menus(window: MainWindow, part: str) -> None:
    add(window, TriangleKind.SCALENE)
    menu = window.canvas.context_menu(Target(part, "shape1", 1))
    # Choose the second entry: a real change for each kind of menu.
    actions = [a for a in menu.actions() if not a.isSeparator()]
    chosen = actions[-1] if part == "body" else actions[1]
    if part == "side":
        # A lone scalene triangle has no equal sides, so the mark is greyed out.
        assert not chosen.isEnabled()
        window.editor.delete_selected()
        add(window, TriangleKind.ISOSCELES)
        menu = window.canvas.context_menu(Target(part, "shape1", 0))
        actions = [a for a in menu.actions() if not a.isSeparator()]
        chosen = actions[1]
    chosen.trigger()
    if part in ("vertex", "angle"):
        assert shapes(window)[0].angles[1].style == "auto"
    elif part == "side":
        assert [s.ticks for s in shapes(window)[0].sides] == [1, 0, 1]
    else:
        assert window.editor.diagram.shapes == []


def test_fits_a_1366_by_768_screen(window: MainWindow) -> None:
    add(window, TriangleKind.SCALENE)
    assert window.minimumSizeHint().width() <= 1366
    assert window.minimumSizeHint().height() <= 700


def test_late_commit_changes_the_shape_the_field_belonged_to(window: MainWindow) -> None:
    add(window, TriangleKind.SCALENE)
    field = find(window, QLineEdit, "vertex0")
    field.setText("P")
    field.setModified(True)
    window.editor.add_triangle(TriangleKind.SCALENE)  # selection moves before the commit
    field.editingFinished.emit()
    first, second = shapes(window)
    assert first.vertices[0].label == "P"
    assert second.vertices[0].label == "D"


def test_copy_picture_and_export_from_the_window(window: MainWindow, tmp_path: Path) -> None:
    window.copy_action.trigger()
    assert "nothing" in window.statusBar().currentMessage()
    add(window, TriangleKind.SCALENE)
    window.copy_action.trigger()
    assert QApplication.clipboard().mimeData().hasImage()
    window.export_to(tmp_path / "out.png")
    assert (tmp_path / "out.png").stat().st_size > 1000


def test_export_dialog_returns_the_chosen_options(window: MainWindow) -> None:
    dialog = ExportDialog(ExportOptions(), "shape1", window)
    assert dialog.options() == ExportOptions()
    dialog.format.setCurrentIndex(2)
    assert not dialog.dpi.isEnabled()
    dialog.fixed_width.setChecked(True)
    dialog.width_mm.setValue(90)
    dialog.selection_only.setChecked(True)
    chosen = dialog.options()
    assert (chosen.format, chosen.width, chosen.shape_id) == (Format.PDF, 90, "shape1")


def add_from_gallery(window: MainWindow, key: str) -> Any:
    window.gallery.itemClicked.emit(window.gallery.entry(key))
    window.canvas.fit()
    settle()
    return shape(window)


def test_every_gallery_entry_adds_a_shape_with_a_working_panel(window: MainWindow) -> None:
    keys = [
        window.gallery.item(row).data(Qt.ItemDataRole.UserRole)
        for row in range(window.gallery.count())
    ]
    for key in filter(None, keys):
        added = add_from_gallery(window, key)
        assert find(window, QLabel, "title").text()
        # Every tab builds, and rotating and undoing leaves the shape as it was.
        before = copy.deepcopy(added)
        window.editor.edit(lambda s: rotate(s, 15))
        settle()
        if shape(window) != before:  # a plain circle looks the same turned
            window.undo_action.trigger()
            settle()
        assert shape(window) == before, key
        window.editor.delete_selected()


def test_rectangle_through_the_panel(window: MainWindow) -> None:
    add_from_gallery(window, "Quadrilaterals/Rectangle")
    for i, name in enumerate("PQRS"):
        type_into(window, f"vertex{i}", name)
    type_into(window, "side1", "8 cm")
    type_into(window, "side2", "5 cm")
    find(window, QCheckBox, "diagonal0").setChecked(True)
    settle()
    find(window, QCheckBox, "diagonal1").setChecked(True)
    settle()
    type_into(window, "length0", "5")
    type_into(window, "length1", "8")
    rectangle = shape(window)
    assert rectangle.side_lengths() == pytest.approx([50, 80, 50, 80])
    assert rectangle.diagonals == [True, True]
    assert [m.label for m in rectangle.vertices] == list("PQRS")


def test_circle_through_the_panel_and_canvas(window: MainWindow) -> None:
    add_from_gallery(window, "Circles/Tangent")
    find(window, QComboBox, "add_feature").activated.emit(
        list(ElementKind).index(ElementKind.RADIUS) + 1
    )
    settle()
    type_into(window, "e1_label", "5 cm")
    type_into(window, "radius", "3,5")
    type_into(window, "e1_at0", "160")
    circle = shape(window)
    assert circle.radius == pytest.approx(35)
    assert circle.elements[1].at == [160]
    assert circle.elements[1].mark.label == "5 cm"
    window.canvas.fit()
    # Drag the tangent's point of contact round to the right-hand side.
    start = window.canvas.to_screen(circle.point_at(circle.elements[0].at[0]))
    end = window.canvas.to_screen(circle.middle + Point(circle.radius * 0.7, -circle.radius * 0.7))
    drag(window, start, end)
    assert shape(window).elements[0].at[0] == pytest.approx(315, abs=1)
    find(window, QPushButton, "e1_remove").click()
    settle()
    assert len(shape(window).elements) == 1


def test_regular_polygon_side_count(window: MainWindow) -> None:
    add_from_gallery(window, "Polygons/Pentagon")
    find(window, QSpinBox, "side_count").setValue(8)
    settle()
    octagon = shape(window)
    assert octagon.count == 8
    assert len({m.label for m in octagon.vertices}) == 8
    assert len(octagon.sides) == 8


@pytest.mark.parametrize("key", ["Quadrilaterals/Kite", "Polygons/Hexagon", "Circles/Sector"])
def test_other_shapes_have_context_menus_that_work(window: MainWindow, key: str) -> None:
    added = add_from_gallery(window, key)
    menu = window.canvas.context_menu(Target("body", added.id))
    before = copy.deepcopy(shape(window))
    for action in menu.actions():
        if action.isCheckable() and not action.isChecked():
            action.trigger()
            break
    else:
        next(a for a in menu.actions() if a.text() == "Show centre").trigger()
    assert shape(window) != before


def test_every_draggable_label_belongs_to_a_mark() -> None:
    for name, make in SAMPLES.items():
        diagram = make()
        for text in render(diagram).items:
            if isinstance(text, Text) and text.key and not text.key.startswith("note/"):
                owner, part, index = text.key.split("/")
                mark = label_mark(diagram.shape(owner), part, int(index))
                assert hasattr(mark, "offset"), (name, text.key)


def test_alternate_angles_through_the_editor(window: MainWindow) -> None:
    add_from_gallery(window, "Lines & Angles/Parallel lines")
    kinds_before = 4  # the corresponding pairs come first in the list
    find(window, QComboBox, "pair").activated.emit(kinds_before + 1)
    settle()
    type_into(window, "transversal", "72")
    first, second = pair_indices(PairKind.ALTERNATE, 0)
    type_into(window, f"angle{first}_label", "72°")
    type_into(window, f"angle{second}_label", "y")
    parallels = shape(window)
    assert parallels.transversal == 72
    assert [m.label for m in parallels.angles if m.label] == ["72°", "y"]
    find(window, QSpinBox, "line_count").setValue(3)
    settle()
    assert len(shape(window).angles) == 12


def test_dragging_an_arm_and_clicking_an_angle(window: MainWindow) -> None:
    setup = add_from_gallery(window, "Lines & Angles/Angles on a straight line")
    start = window.canvas.to_screen(setup.ray_end(1))
    end = window.canvas.to_screen(setup.vertex + direction(100) * 30)
    drag(window, start, end)
    assert shape(window).sector(0)[1] == pytest.approx(100, abs=1)
    inside = window.canvas.to_screen(setup.vertex + direction(40) * 7)
    target = window.canvas.target_at(inside)
    assert target == Target("angle", setup.id, 0)
    menu = window.canvas.context_menu(target)
    next(a for a in menu.actions() if a.text() == "Triple arc (for equal angles)").trigger()
    assert shape(window).angles[0].arcs == 3


@pytest.mark.parametrize(
    ("key", "entry"),
    [
        ("Lines & Angles/Line segment", "Dashed line"),  # equal marks: greyed out when alone
        ("Lines & Angles/Parallel lines", "Dashed line"),
        ("Lines & Angles/Perpendicular lines", "Show the length"),
    ],
)
def test_line_menus(window: MainWindow, key: str, entry: str) -> None:
    added = add_from_gallery(window, key)
    menu = window.canvas.context_menu(Target("side", added.id, 0))
    before = copy.deepcopy(added)
    next(a for a in menu.actions() if a.text() == entry).trigger()
    assert shape(window) != before


def test_arm_panel(window: MainWindow) -> None:
    add_from_gallery(window, "Lines & Angles/Angles around a point")
    find(window, QPushButton, "add_ray").click()
    settle()
    assert len(shape(window).rays) == 4
    type_into(window, "ray_length0", "4,5")
    assert shape(window).rays[0].length == pytest.approx(45)
    find(window, QPushButton, "remove_ray1").click()
    settle()
    assert len(shape(window).rays) == 3


def test_dropping_a_handle_lands_on_whole_numbers(window: MainWindow) -> None:
    triangle = add(window, TriangleKind.SCALENE)
    window.editor.edit(lambda s: set_whole_numbers(s, True), triangle.id)
    settle()
    corner = shape(window).points[2]
    start = window.canvas.to_screen(corner)
    drag(window, start, start + QPointF(97.0, -61.0))
    dropped = shape(window)
    assert dropped.points[2] != corner  # it really moved
    assert all(abs(length - round(length / 10) * 10) < 0.1 for length in dropped.side_lengths())
