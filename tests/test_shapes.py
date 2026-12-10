"""Quadrilaterals, regular polygons and circles keep their properties through any edit."""

import json
import random

import pytest

from geostudio.model import quad_constraints as q
from geostudio.model.annotations import Shading
from geostudio.model.constraints import ConstraintError
from geostudio.model.document import Diagram, from_dict, to_dict
from geostudio.model.editing import (
    flip,
    handles,
    move_handle,
    rotate,
    set_angle,
    set_side_length,
    translate,
)
from geostudio.model.factory import (
    change_quad_kind,
    new_circle,
    new_quadrilateral,
    new_regular_polygon,
    new_triangle,
    next_letters,
)
from geostudio.model.geometry import Point, cross, distance, dot, hatch_segments
from geostudio.model.shapes import ElementKind, QuadKind, Quadrilateral
from geostudio.render.primitives import Path
from geostudio.render.sizing import render_for_export
from geostudio.render.svg import render, render_svg

K = QuadKind


def parallel(a: Point, b: Point) -> bool:
    return abs(cross(a.unit(), b.unit())) < 1e-6


def assert_valid(shape: Quadrilateral) -> None:
    a, b, c, d = shape.points
    sides, angles = shape.side_lengths(), shape.angle_values()
    assert sum(angles) == pytest.approx(360)
    if shape.kind in (K.SQUARE, K.RECTANGLE):
        assert angles == pytest.approx([90] * 4)
    if shape.kind in (K.SQUARE, K.RHOMBUS):
        assert sides == pytest.approx([sides[0]] * 4)
    if shape.kind in (K.SQUARE, K.RECTANGLE, K.PARALLELOGRAM, K.RHOMBUS):
        assert parallel(b - a, c - d) and parallel(c - b, d - a)
    if shape.kind == K.TRAPEZIUM:
        assert parallel(c - b, a - d)
    if shape.kind == K.KITE:
        assert distance(a, b) == pytest.approx(distance(a, d))
        assert distance(c, b) == pytest.approx(distance(c, d))
        assert dot(c - a, d - b) == pytest.approx(0, abs=1e-6)
    assert q.is_usable(shape.points)


@pytest.mark.parametrize("kind", list(QuadKind))
def test_quadrilateral_type_holds_after_many_drags(kind: QuadKind) -> None:
    quad = new_quadrilateral("q", kind)
    assert_valid(quad)
    rng = random.Random(7)
    changed = 0
    for _ in range(300):
        index = rng.randrange(4)
        before = quad.points
        nudge = Point(rng.uniform(-12, 12), rng.uniform(-12, 12))
        move_handle(quad, index, quad.points[index] + nudge)
        changed += quad.points != before
        assert_valid(quad)
    assert changed > 100


@pytest.mark.parametrize("kind", list(QuadKind))
@pytest.mark.parametrize("index", [0, 1, 2, 3])
def test_typed_quadrilateral_side(kind: QuadKind, index: int) -> None:
    quad = new_quadrilateral("q", kind)
    wanted = quad.side_length(index) * 1.04
    set_side_length(quad, index, wanted)
    assert quad.side_length(index) == pytest.approx(wanted)
    assert_valid(quad)


@pytest.mark.parametrize("kind", [K.PARALLELOGRAM, K.RHOMBUS, K.TRAPEZIUM, K.KITE, K.IRREGULAR])
def test_typed_quadrilateral_angle(kind: QuadKind) -> None:
    indices = [0, 2] if kind == K.KITE else [0, 1, 2, 3]
    for index in indices:
        quad = new_quadrilateral("q", kind)
        wanted = quad.angle(index) - 5
        set_angle(quad, index, wanted)
        assert quad.angle(index) == pytest.approx(wanted)
        assert_valid(quad)


def test_refused_quadrilateral_values() -> None:
    with pytest.raises(ConstraintError, match="90"):
        set_angle(new_quadrilateral("q", K.SQUARE), 0, 80)
    with pytest.raises(ConstraintError, match="Drag"):
        set_angle(new_quadrilateral("q", K.KITE), 1, 80)
    with pytest.raises(ConstraintError):
        set_angle(new_quadrilateral("q", K.RHOMBUS), 0, 200)
    with pytest.raises(ConstraintError):
        set_side_length(new_quadrilateral("q", K.KITE), 0, 5)
    with pytest.raises(ConstraintError):
        set_side_length(new_quadrilateral("q"), 0, 0.5)


def test_crossing_drag_is_refused() -> None:
    quad = new_quadrilateral("q", K.IRREGULAR)
    before = quad.points
    move_handle(quad, 0, Point(60, -20))
    assert quad.points == before


@pytest.mark.parametrize("kind", list(QuadKind))
def test_changing_type_gives_a_valid_shape(kind: QuadKind) -> None:
    quad = new_quadrilateral("q", K.IRREGULAR)
    change_quad_kind(quad, kind)
    assert_valid(quad)


@pytest.mark.parametrize("sides", range(5, 11))
def test_regular_polygon_stays_regular(sides: int) -> None:
    shape = new_regular_polygon("p", sides)
    # It sits on a flat base.
    lows = sorted(p.y for p in shape.points)
    assert lows[0] == pytest.approx(lows[1])
    move_handle(shape, 2, shape.points[2] + Point(9, -4))
    set_side_length(shape, 0, 25)
    assert shape.side_lengths() == pytest.approx([25] * sides)
    assert shape.angle_values() == pytest.approx([180 * (sides - 2) / sides] * sides)
    with pytest.raises(ConstraintError):
        set_angle(shape, 0, 90)
    with pytest.raises(ConstraintError):
        set_side_length(shape, 0, 0.1)
    points = shape.points
    move_handle(shape, 0, shape.centre())
    assert shape.points == points


def test_circle_handles() -> None:
    circle = new_circle("c", ElementKind.CHORD, ElementKind.TANGENT)
    assert len(handles(circle)) == 2 + 2 + 1
    move_handle(circle, 0, Point(0, 0))
    assert circle.middle == Point(0, 0)
    move_handle(circle, 1, Point(40, 0))
    assert circle.radius == 40
    move_handle(circle, 4, Point(0, 100))
    assert circle.elements[1].at == [90]
    move_handle(circle, 2, circle.middle)
    assert circle.elements[0].at[0] == 200


def test_flipping_a_sector_keeps_its_size() -> None:
    circle = new_circle("c", ElementKind.SECTOR)
    element = circle.elements[0]
    sweep = (element.at[1] - element.at[0]) % 360
    for horizontal in (True, False):
        flip(circle, horizontal)
        assert (element.at[1] - element.at[0]) % 360 == pytest.approx(sweep)
    rotate(circle, 33)
    translate(circle, Point(1, 2))
    assert (element.at[1] - element.at[0]) % 360 == pytest.approx(sweep)


@pytest.mark.parametrize("kind", list(ElementKind))
def test_every_circle_feature_renders_saves_and_resizes(kind: ElementKind) -> None:
    circle = new_circle("c", kind)
    circle.elements[0].mark.show_value = True
    circle.elements[0].mark.label = ""
    diagram = Diagram([circle])
    restored = from_dict(json.loads(json.dumps(to_dict(diagram))))
    assert restored == diagram
    assert render_svg(restored) == render_svg(diagram)
    assert render_for_export(diagram, width=110).area.width == pytest.approx(110)
    # Without the outline the feature still draws.
    circle.show_circle = False
    assert render(diagram).items


def test_every_polygon_type_round_trips() -> None:
    quad = new_quadrilateral("a", K.KITE)
    quad.diagonals = [True, False]
    quad.shading = Shading.HATCH
    polygon = new_regular_polygon("b", 7)
    polygon.set_all_radii(True)
    diagram = Diagram([new_triangle("t"), quad, polygon])
    restored = from_dict(json.loads(json.dumps(to_dict(diagram))))
    assert restored == diagram
    assert diagram.used_labels() >= set("ABCDEFG")


def test_hatching_stays_inside_a_concave_shape() -> None:
    dart = [Point(25, 45), Point(0, 0), Point(25, 15), Point(50, 0)]
    segments = hatch_segments(dart, 2)
    assert len(segments) > 10
    for a, b in segments:
        middle = (a + b) * 0.5
        # Nothing is drawn in the notch below the inner corner.
        assert not (middle.y < 10 and 18 < middle.x < 32)


def test_hatching_is_drawn_as_plain_lines() -> None:
    quad = new_quadrilateral("q")
    quad.shading = Shading.HATCH
    thin = [i for i in render(Diagram([quad])).items if isinstance(i, Path) and i.width_factor < 1]
    assert len(thin) > 10
    assert "pattern" not in render_svg(Diagram([quad]))


def test_new_shapes_avoid_used_letters() -> None:
    circle = new_circle("c", ElementKind.TANGENT, ElementKind.CHORD, used={"P"})
    labels = [m.label for e in circle.elements for m in e.points]
    assert len(set(labels)) == len(labels)
    assert "P" not in labels and "O" not in labels
    assert next_letters(set(labels), 1)[0] not in labels


def test_cyclic_quadrilateral_cannot_be_dragged_into_a_bow_tie() -> None:
    circle = new_circle("c", ElementKind.CYCLIC_QUADRILATERAL)
    before = list(circle.elements[0].at)
    # Drag the first corner past the second.
    move_handle(circle, 2, circle.point_at(before[1] + 20))
    assert circle.elements[0].at == before
    move_handle(circle, 2, circle.point_at(before[0] + 20))
    assert circle.elements[0].at[0] == pytest.approx(before[0] + 20)
