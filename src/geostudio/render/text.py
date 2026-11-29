"""Text as glyph outlines from the bundled fonts, so output never depends on installed fonts."""

import re
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

FONT_DIR = Path(__file__).parents[1] / "resources" / "fonts"
UPRIGHT_FONT = "DejaVuSans.ttf"
ITALIC_FONT = "DejaVuSans-Oblique.ttf"
UNITS = {"mm", "cm", "m", "km"}


@dataclass(frozen=True)
class Glyph:
    """One character: an outline in font units, placed `x` mm along the baseline."""

    path: str
    x: float
    scale: float  # mm per font unit


@dataclass(frozen=True)
class TextShape:
    """A laid-out line of text. The origin is the left end of the baseline."""

    glyphs: tuple[Glyph, ...]
    width: float
    # Ink bounds relative to the origin, y pointing up.
    left: float
    bottom: float
    right: float
    top: float


class _Font:
    def __init__(self, filename: str) -> None:
        font = TTFont(FONT_DIR / filename)
        self.units_per_em: int = font["head"].unitsPerEm
        self.cmap: dict[int, str] = font.getBestCmap()
        self.glyph_set = font.getGlyphSet()

    @cache  # noqa: B019 - there are only two instances and they live as long as the program
    def glyph(self, character: str) -> tuple[str, float, tuple[float, float, float, float] | None]:
        """Outline, advance width and ink bounds of a character, in font units."""
        name = self.cmap.get(ord(character), ".notdef")
        glyph = self.glyph_set[name]
        path_pen = SVGPathPen(self.glyph_set)
        glyph.draw(path_pen)
        bounds_pen = BoundsPen(self.glyph_set)
        glyph.draw(bounds_pen)
        return path_pen.getCommands(), glyph.width, bounds_pen.bounds


@cache
def _font(filename: str) -> _Font:
    return _Font(filename)


def italic_runs(text: str) -> list[bool]:
    """Which characters a maths textbook sets in italics.

    Variables (`x`, `3y`, `θ`) are italic. Digits, symbols, words and units (`7 cm`) are not.
    """
    flags = [False] * len(text)
    for match in re.finditer(r"[^\W\d_]+", text):
        word = match.group()
        before = text[: match.start()].rstrip()
        is_unit = word in UNITS and before[-1:].isdigit() and text[match.start() - 1] == " "
        if len(word) <= 2 and not is_unit:
            flags[match.start() : match.end()] = [True] * len(word)
    return flags


def shape_text(text: str, size: float, italics: list[bool]) -> TextShape:
    """Lay out `text` at `size` mm, with italics chosen per character."""
    glyphs: list[Glyph] = []
    pen_x = 0.0
    boxes: list[tuple[float, float, float, float]] = []
    for character, italic in zip(text, italics, strict=True):
        font = _font(ITALIC_FONT if italic else UPRIGHT_FONT)
        path, advance, bounds = font.glyph(character)
        scale = size / font.units_per_em
        if path and bounds:
            glyphs.append(Glyph(path, pen_x, scale))
            x0, y0, x1, y1 = bounds
            boxes.append((pen_x + x0 * scale, y0 * scale, pen_x + x1 * scale, y1 * scale))
        pen_x += advance * scale
    if not boxes:
        return TextShape((), pen_x, 0.0, 0.0, pen_x, 0.0)
    return TextShape(
        tuple(glyphs),
        pen_x,
        min(b[0] for b in boxes),
        min(b[1] for b in boxes),
        max(b[2] for b in boxes),
        max(b[3] for b in boxes),
    )
