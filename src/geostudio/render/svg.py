"""Diagram to SVG. This is the only rendering path: the canvas and all exports use it.

Only features that Qt's SVG renderer supports are written: no clip paths, patterns or markers.
"""

from collections.abc import Callable
from dataclasses import dataclass

from geostudio.model.document import Diagram
from geostudio.model.geometry import Point
from geostudio.render.layout import bounds_of, layout
from geostudio.render.primitives import Arc, Bounds, Dot, Path, Primitive, Ring, Text
from geostudio.render.style import EXAM, Style

DEFAULT_MARGIN = 3.0


@dataclass(frozen=True)
class Rendering:
    """An SVG document and the part of the model plane it shows (margin included)."""

    svg: str
    area: Bounds
    items: tuple[Primitive, ...]


def _number(value: float, places: int = 3) -> str:
    text = f"{value:.{places}f}".rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text


def render(
    diagram: Diagram,
    style: Style = EXAM,
    margin: float = DEFAULT_MARGIN,
    width: float | None = None,
) -> Rendering:
    """Render a diagram, cropped to its content plus `margin` mm.

    A `width` centres the content in a picture exactly that many mm wide.
    """
    items = layout(diagram, style)
    inner = bounds_of(items, style.line_width)
    area = Bounds(
        inner.left - margin, inner.bottom - margin, inner.right + margin, inner.top + margin
    )

    if width is not None:
        spare = (width - area.width) / 2
        area = Bounds(area.left - spare, area.bottom, area.right + spare, area.top)

    def xy(p: Point) -> str:
        return f"{_number(p.x - area.left)} {_number(area.top - p.y)}"

    across, down = _number(area.width), _number(area.height)
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{across}mm" height="{down}mm" '
        f'viewBox="0 0 {across} {down}">'
    ]
    for item in items:
        lines.append(_element(item, style, xy, area))
    lines.append("</svg>")
    return Rendering("\n".join(lines) + "\n", area, tuple(items))


def render_svg(diagram: Diagram, style: Style = EXAM, margin: float = DEFAULT_MARGIN) -> str:
    """Just the SVG text of `render`."""
    return render(diagram, style, margin).svg


def _stroke(style: Style, dash: tuple[float, ...], round_cap: bool, factor: float = 1.0) -> str:
    cap = "round" if round_cap else "butt"
    text = (
        f'stroke="{style.colour}" stroke-width="{_number(style.line_width * factor)}" '
        f'stroke-linecap="{cap}" stroke-linejoin="round"'
    )
    if dash:
        text += f' stroke-dasharray="{",".join(_number(d) for d in dash)}"'
    return text


def _element(item: Primitive, style: Style, xy: Callable[[Point], str], area: Bounds) -> str:
    style = item.style or style
    if isinstance(item, Path):
        data = "M " + " L ".join(xy(p) for p in item.points) + (" Z" if item.closed else "")
        fill = item.fill or "none"
        stroke = 'stroke="none"'
        if item.stroke:
            stroke = _stroke(style, item.dash, item.round_cap, item.width_factor)
        return f'<path d="{data}" fill="{fill}" {stroke}/>'
    if isinstance(item, Arc):
        radius = _number(item.radius)
        large = 1 if item.sweep > 180 else 0
        first = item.point_at(item.start)
        last = item.point_at(item.start + item.sweep)
        # Anticlockwise in the model is sweep-flag 0 once the y-axis is flipped.
        data = f"M {xy(first)} A {radius} {radius} 0 {large} 0 {xy(last)}"
        if item.sweep >= 359.9:
            # An arc cannot end where it starts, so a full turn is two half turns.
            halfway = xy(item.point_at(item.start + 180))
            data = (
                f"M {xy(first)} A {radius} {radius} 0 0 0 {halfway} "
                f"A {radius} {radius} 0 0 0 {xy(first)}"
            )
        return f'<path d="{data}" fill="none" {_stroke(style, item.dash, True)}/>'
    if isinstance(item, Ring):
        x, y = xy(item.centre).split()
        radius = _number(item.radius)
        return f'<circle cx="{x}" cy="{y}" r="{radius}" fill="none" {_stroke(style, (), True)}/>'
    if isinstance(item, Dot):
        x, y = xy(item.centre).split()
        return f'<circle cx="{x}" cy="{y}" r="{_number(item.radius)}" fill="{style.colour}"/>'
    assert isinstance(item, Text)
    origin = item.origin()
    placement = f"translate({_number(origin.x - area.left)} {_number(area.top - origin.y)})"
    if item.angle:
        placement += f" rotate({_number(-item.angle)})"
    glyphs = "".join(
        f'<path transform="translate({_number(g.x)} 0) '
        f'scale({_number(g.scale, 7)} {_number(-g.scale, 7)})" d="{g.path}"/>'
        for g in item.shape.glyphs
    )
    return f'<g transform="{placement}" fill="{style.colour}" stroke="none">{glyphs}</g>'
