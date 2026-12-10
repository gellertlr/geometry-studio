"""Whole-number diagrams: lengths in whole centimetres, angles in whole degrees.

`make_whole` rounds what a shape currently measures, as far as the shape's rules allow:
a rectangle can have whole sides and angles, but a triangle with whole sides usually does not
have whole angles. Where a value cannot be whole, it is left as it is and shown rounded.
"""

import contextlib

from geostudio.model import constraints, editing, lines, quad_constraints
from geostudio.model.constraints import ConstraintError
from geostudio.model.geometry import direction, heading
from geostudio.model.shapes import (
    AngleSetup,
    AngleSetupKind,
    Circle,
    LineShape,
    ParallelSet,
    Polygon,
    Quadrilateral,
    RegularPolygon,
    Shape,
    Triangle,
    TriangleKind,
)

SMALLEST = 10.0  # mm: a whole-number length is at least 1 cm
TOLERANCE = 0.05  # mm or degrees: closer than this already counts as whole
FREE_TRIANGLES = (TriangleKind.SCALENE, TriangleKind.ACUTE, TriangleKind.OBTUSE)


def round_cm(millimetres: float) -> float:
    """The nearest whole number of centimetres, in mm, and at least 1 cm."""
    return max(SMALLEST, round(millimetres / 10.0) * 10.0)


def make_whole(shape: Shape) -> None:
    """Round the shape's lengths to whole cm and its angles to whole degrees, in place."""
    if isinstance(shape, Circle):
        _circle(shape)
    elif isinstance(shape, AngleSetup):
        _setup(shape)
    elif isinstance(shape, ParallelSet):
        _parallels(shape)
    elif isinstance(shape, LineShape):
        _line(shape)
    else:
        _polygon(shape)


def set_whole_numbers(shape: Shape, on: bool) -> None:
    """Switch the option, and round the shape when it goes on."""
    shape.whole_numbers = on
    if on:
        make_whole(shape)


def _sides_whole(shape: Polygon) -> bool:
    return all(
        abs(shape.side_length(i) - round_cm(shape.side_length(i))) <= TOLERANCE
        for i in range(shape.count)
    )


def _polygon(shape: Polygon) -> None:
    if isinstance(shape, RegularPolygon):
        _try(shape, lambda: editing.set_side_length(shape, 0, round_cm(shape.side_length(0))))
        return
    if isinstance(shape, Triangle) and shape.kind in FREE_TRIANGLES:
        _free_triangle(shape)
        return
    for _ in range(3):  # setting one side can disturb another, so go round a few times
        if _sides_whole(shape):
            break
        for i in range(shape.count):
            target = round_cm(shape.side_length(i))
            if abs(shape.side_length(i) - target) > TOLERANCE:
                _try(shape, lambda i=i, target=target: editing.set_side_length(shape, i, target))
    if isinstance(shape, Quadrilateral) and _sides_whole(shape):
        _quad_angles(shape)


def _free_triangle(triangle: Triangle) -> None:
    lengths = [round_cm(length) for length in triangle.side_lengths()]
    longest = max(range(3), key=lambda i: lengths[i])
    others = sum(lengths) - lengths[longest]
    if lengths[longest] >= others:
        lengths[longest] = others - SMALLEST  # keep it a triangle
    with contextlib.suppress(ConstraintError):
        triangle.points = constraints.build_from_sides(triangle, lengths)


def _quad_angles(quad: Quadrilateral) -> None:
    for i in range(quad.count):
        target = float(round(quad.angle(i)))
        if abs(quad.angle(i) - target) <= TOLERANCE:
            continue
        before = list(quad.points)
        try:
            quad.points = quad_constraints.set_angle(quad, i, target)
        except ConstraintError:
            quad.points = before
            continue
        if not _sides_whole(quad):  # an angle must not cost a whole side
            quad.points = before


def _try(shape: Polygon, change: object) -> None:
    before = list(shape.points)
    try:
        assert callable(change)
        change()
    except ConstraintError:
        shape.points = before


def _circle(circle: Circle) -> None:
    circle.radius = round_cm(circle.radius)
    for element in circle.elements:
        element.at = [float(round(a)) for a in element.at]
        if element.length:
            element.length = round_cm(element.length)


def _setup(setup: AngleSetup) -> None:
    for ray in setup.rays:
        ray.heading = float(round(ray.heading)) % 360.0
        ray.length = round_cm(ray.length)
    if setup.kind == AngleSetupKind.SINGLE:
        lines.sync_single(setup)


def _parallels(parallels: ParallelSet) -> None:
    parallels.transversal = float(round(parallels.transversal))
    parallels.length = round_cm(parallels.length)
    parallels.spacing = round_cm(parallels.spacing)
    parallels.overhang = round_cm(parallels.overhang)


def _line(line: LineShape) -> None:
    vector = line.end - line.start
    length = round_cm(vector.length)
    degrees = float(round(heading(vector)))
    line.end = line.start + direction(degrees) * length
