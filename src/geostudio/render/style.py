"""Drawing style. Lengths are millimetres, font size is points."""

from dataclasses import dataclass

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
