"""Ticks and arrows on a pair of sides sit in the same order along the reading direction."""

import pytest

from geostudio.model.document import Diagram
from geostudio.model.editing import rotate
from geostudio.model.factory import new_quadrilateral
from geostudio.model.geometry import Point
from geostudio.model.shapes import QuadKind, Quadrilateral
from geostudio.model.side_marks import set_group_mark
from geostudio.render.layout import layout
from geostudio.render.primitives import Path
from geostudio.render.style import EXAM


def centre(points: tuple[Point, ...]) -> Point:
    return Point(sum(p.x for p in points) / len(points), sum(p.y for p in points) / len(points))


def reading(a: Point, b: Point) -> Point:
    """Up a side that is nearer vertical, otherwise left to right."""
    d = (b - a).unit()
    if abs(d.y) > abs(d.x):
        return d if d.y > 0 else -d
    return d if d.x > 0 else -d


def offsets(quad: Quadrilateral, side: int) -> float:
    """How far the arrow sits ahead of the ticks on one side, along the reading direction."""
    diagram = Diagram([quad])
    set_group_mark(diagram, quad.id, side, "ticks", 1)
    set_group_mark(diagram, quad.id, side, "arrows", 1)
    items = [p for p in layout(diagram, EXAM) if isinstance(p, Path) and not p.closed]
    ticks = [
        p
        for p in items
        if len(p.points) == 2 and (p.points[1] - p.points[0]).length <= EXAM.tick_length + 1e-6
    ]
    arrows = [p for p in items if len(p.points) == 3]
    assert len(ticks) >= 2 and len(arrows) == 2  # a mark on each of the pair
    start, end = quad.side_ends(side)
    middle = (start + end) * 0.5
    direction = reading(start, end)
    results = []
    for partner in (side, (side + 2) % 4):
        a, b = quad.side_ends(partner)
        here = (a + b) * 0.5
        near_tick = min(ticks, key=lambda p: (centre(p.points) - here).length)
        near_arrow = min(arrows, key=lambda p: (centre(p.points) - here).length)
        gap = centre(near_arrow.points) - centre(near_tick.points)
        results.append(gap.x * direction.x + gap.y * direction.y)
    assert middle is not None
    assert results[0] == pytest.approx(results[1], abs=1e-6)
    return results[0]


@pytest.mark.parametrize("kind", [QuadKind.RECTANGLE, QuadKind.PARALLELOGRAM, QuadKind.RHOMBUS])
@pytest.mark.parametrize("side", [0, 1])
def test_both_sides_of_a_pair_show_ticks_and_arrows_in_the_same_order(
    kind: QuadKind, side: int
) -> None:
    quad = new_quadrilateral("q", kind)
    assert offsets(quad, side) > 0  # arrows ahead of ticks, along the reading direction


@pytest.mark.parametrize("degrees", [37, 90, 123, 200])
@pytest.mark.parametrize("side", [0, 1])
def test_the_order_survives_turning_the_shape(degrees: int, side: int) -> None:
    quad = new_quadrilateral("q", QuadKind.RECTANGLE)
    rotate(quad, degrees)
    assert offsets(quad, side) > 0
