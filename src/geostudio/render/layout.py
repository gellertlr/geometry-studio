"""Turns a diagram into drawing primitives."""

from dataclasses import replace

from geostudio.model.document import Diagram
from geostudio.model.geometry import Point
from geostudio.model.shapes import AngleSetup, Circle, LineShape, ParallelSet
from geostudio.render.builder import Builder
from geostudio.render.circles import draw_circle
from geostudio.render.collisions import avoid_collisions
from geostudio.render.polygons import draw_polygon
from geostudio.render.primitives import Bounds, Primitive
from geostudio.render.straight import draw_angle_setup, draw_line, draw_parallels
from geostudio.render.style import Style, apply_look


def layout(diagram: Diagram, style: Style) -> list[Primitive]:
    """All primitives of a diagram, in the order they should be painted."""
    builder = Builder(diagram, style)
    for shape in diagram.shapes:
        own = apply_look(style, shape.look)
        builder.style = own
        builder.whole = shape.whole_numbers
        counts = (len(builder.fills), len(builder.lines), len(builder.labels))
        if isinstance(shape, Circle):
            draw_circle(builder, shape)
        elif isinstance(shape, AngleSetup):
            draw_angle_setup(builder, shape)
        elif isinstance(shape, ParallelSet):
            draw_parallels(builder, shape)
        elif isinstance(shape, LineShape):
            draw_line(builder, shape)
        else:
            draw_polygon(builder, shape)
        if own != style:
            _tag(builder, counts, own)
    builder.style = style
    builder.whole = False
    _notes(builder, diagram)
    drawn = [*builder.lines, *builder.labels]
    moved = avoid_collisions(drawn, style.line_width)
    return [*builder.fills, *moved]


def _tag(builder: Builder, counts: tuple[int, int, int], own: Style) -> None:
    """Mark what was just drawn as using the shape's own look."""
    for items, start in (
        (builder.fills, counts[0]),
        (builder.lines, counts[1]),
        (builder.labels, counts[2]),
    ):
        for number in range(start, len(items)):
            items[number] = replace(items[number], style=own)


def bounds_of(items: list[Primitive], line_width: float) -> Bounds:
    """Rectangle around everything. An empty diagram gives a zero-sized rectangle."""
    if not items:
        return Bounds(0.0, 0.0, 0.0, 0.0)
    total = items[0].bounds(line_width)
    for item in items[1:]:
        total = total.union(item.bounds(line_width))
    return total


def _notes(b: Builder, diagram: Diagram) -> None:
    drawn = [*b.fills, *b.lines, *b.labels]
    area = bounds_of(drawn, b.style.line_width)
    below = area.bottom - b.style.label_gap * 2
    for number, note in enumerate(diagram.notes):
        if not note.text:
            continue
        text = b.plain_text(note.text)
        if note.position is None:
            below -= b.style.font_size * 0.6
            centre = Point((area.left + area.right) / 2, below)
            below -= b.style.font_size * 0.7
        else:
            centre = note.position
        b.label(text, centre, key=f"note/{number}")
