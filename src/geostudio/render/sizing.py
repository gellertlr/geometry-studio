"""What to export: crop margin, fixed width and selection."""

import copy

from geostudio.model.annotations import SideMark
from geostudio.model.document import Diagram
from geostudio.model.formatting import format_length
from geostudio.model.geometry import Point, distance
from geostudio.model.shapes import (
    AngleSetup,
    Circle,
    ElementKind,
    LineShape,
    ParallelSet,
)
from geostudio.render.style import EXAM, Style
from geostudio.render.svg import DEFAULT_MARGIN, Rendering, render


def only_shape(diagram: Diagram, shape_id: str) -> Diagram:
    """A diagram holding just one shape. Page notes are left out."""
    return Diagram([diagram.shape(shape_id)], [], diagram.decimal_separator)


def scaled(diagram: Diagram, factor: float) -> Diagram:
    """A copy with the geometry resized. Text, line widths and label nudges stay as they are.

    Computed labels would show the new size, so they are written out first.
    """
    result = copy.deepcopy(diagram)
    separator = diagram.decimal_separator
    for shape in result.shapes:
        if isinstance(shape, Circle):
            _scale_circle(shape, factor, separator)
            continue
        if isinstance(shape, AngleSetup | ParallelSet | LineShape):
            _scale_straight(shape, factor, separator)
            continue
        for index, side in enumerate(shape.sides):
            if side.show_value and not side.label:
                side.label = format_length(
                    shape.side_length(index), separator, shape.whole_numbers
                )
        shape.points = [p * factor for p in shape.points]
        for exterior in shape.exterior_angles:
            exterior.length *= factor
    for note in result.notes:
        if note.position is not None:
            note.position = Point(note.position.x * factor, note.position.y * factor)
    return result


def _scale_circle(circle: Circle, factor: float, separator: str) -> None:
    for element in circle.elements:
        mark = element.mark
        if mark.show_value and not mark.label:
            length = circle.radius
            if element.kind == ElementKind.DIAMETER:
                length = 2 * circle.radius
            elif element.kind in (ElementKind.CHORD, ElementKind.SEGMENT):
                length = distance(*(circle.point_at(t) for t in element.at))
            mark.label = format_length(length, separator, circle.whole_numbers)
        element.length *= factor
    circle.middle = circle.middle * factor
    circle.radius *= factor


def _written_out(mark: SideMark, length: float, separator: str, whole: bool = False) -> None:
    if mark.show_value and not mark.label:
        mark.label = format_length(length, separator, whole)


def _scale_straight(
    shape: AngleSetup | ParallelSet | LineShape, factor: float, separator: str
) -> None:
    if isinstance(shape, AngleSetup):
        shape.vertex = shape.vertex * factor
        for ray in shape.rays:
            _written_out(ray.mark, ray.length, separator, shape.whole_numbers)
            ray.length *= factor
    elif isinstance(shape, ParallelSet):
        for index, mark in enumerate(shape.lines):
            _written_out(mark, distance(*shape.line_ends(index)), separator, shape.whole_numbers)
        shape.middle = shape.middle * factor
        shape.length *= factor
        shape.spacing *= factor
        shape.overhang *= factor
    else:
        _written_out(
            shape.mark, distance(shape.start, shape.end), separator, shape.whole_numbers
        )
        shape.start, shape.end = shape.start * factor, shape.end * factor


def render_for_export(
    diagram: Diagram,
    style: Style = EXAM,
    margin: float = DEFAULT_MARGIN,
    width: float | None = None,
) -> Rendering:
    """Render cropped to content, optionally rescaling the drawing to an exact `width` in mm."""
    natural = render(diagram, style, margin)
    if width is None:
        return natural
    if not diagram.shapes:
        raise ValueError("There is no shape to resize.")

    original = scaled(diagram, 1.0)  # writes out computed lengths before any resizing

    def width_at(factor: float) -> float:
        return render(scaled(original, factor), style, margin).area.width

    # Width grows with the scale factor but not proportionally, because labels keep their
    # size. Bisection copes with the jumps when a label moves inside or outside an angle.
    low, high = 0.02, 1.0
    if width_at(low) > width:
        raise ValueError(f"The labels do not fit in {width:g} mm. Choose a wider export.")
    while width_at(high) <= width:
        high *= 2
        if high > 64:
            raise ValueError(f"The drawing cannot be made {width:g} mm wide.")
    for _ in range(40):
        middle = (low + high) / 2
        if width_at(middle) > width:
            high = middle
        else:
            low = middle
    # `low` is never too wide; any remaining difference is shared between the side margins.
    return render(scaled(original, low), style, margin, width)
