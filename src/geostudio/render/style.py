"""Drawing style. Lengths are millimetres, font size is points."""

from dataclasses import asdict, dataclass, fields, replace
from typing import Any

MM_PER_POINT = 25.4 / 72


@dataclass(frozen=True)
class Style:
    """How a diagram is drawn. The defaults are the exam (black and white) preset."""

    line_width: float = 0.35
    colour: str = "#000000"
    font_size_pt: float = 11.0
    italic_variables: bool = True
    arc_radius: float = 6.0
    arc_spacing: float = 0.9
    right_angle_size: float = 3.2
    tick_length: float = 2.6
    tick_spacing: float = 1.0
    arrow_size: float = 2.2
    dash: tuple[float, float] = (2.0, 1.2)
    dot_radius: float = 0.6
    hatch_spacing: float = 1.8
    label_gap: float = 1.2
    fill: str = "#d9d9d9"

    @property
    def font_size(self) -> float:
        """Font size in millimetres."""
        return self.font_size_pt * MM_PER_POINT


EXAM = Style()

BOLD = replace(
    EXAM,
    line_width=0.7,
    font_size_pt=14.0,
    arc_radius=7.5,
    arc_spacing=1.2,
    right_angle_size=4.0,
    tick_length=3.4,
    tick_spacing=1.3,
    arrow_size=3.0,
    dash=(3.0, 1.8),
    dot_radius=0.9,
    hatch_spacing=2.4,
    label_gap=1.5,
)
COLOUR = replace(EXAM, colour="#1b3a8f", fill="#cfe0ff")

PRESETS: dict[str, Style] = {
    "Exam (black & white)": EXAM,
    "Bold (projector)": BOLD,
    "Colour (worksheet)": COLOUR,
}


LOOK_KEYS = ("line_width", "colour", "font_size_pt", "arc_radius", "tick_length")


def apply_look(style: Style, look: dict[str, Any]) -> Style:
    """`style` with one shape's overrides applied. Unknown or empty entries are ignored."""
    values = {k: v for k, v in look.items() if k in LOOK_KEYS and v not in (None, "")}
    return replace(style, **values) if values else style


def style_to_dict(style: Style) -> dict[str, Any]:
    """A JSON-ready dictionary."""
    return asdict(style)


def style_from_dict(data: dict[str, Any]) -> Style:
    """Rebuild a style. Missing fields keep their defaults and unknown ones are ignored."""
    known = {f.name for f in fields(Style)}
    values = {k: v for k, v in data.items() if k in known}
    if "dash" in values:
        values["dash"] = (float(values["dash"][0]), float(values["dash"][1]))
    return Style(**values)
