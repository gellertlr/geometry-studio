"""Headless export of every format."""

import re
from pathlib import Path

import pytest
from PySide6.QtGui import QImage
from samples import SAMPLES, isosceles_find_x, polygon, right_with_altitude

from geostudio.app import create_application
from geostudio.io.export import (
    ExportOptions,
    Format,
    clipboard_data,
    export,
    rendering_for,
)
from geostudio.model.document import Diagram
from geostudio.render.primitives import Text
from geostudio.render.sizing import only_shape

POINTS_PER_MM = 72 / 25.4


@pytest.fixture(autouse=True)
def qt_application() -> None:
    create_application([])


@pytest.mark.parametrize("dpi", [150, 300, 600])
def test_png_has_the_true_printed_size(tmp_path: Path, dpi: int) -> None:
    diagram = isosceles_find_x()
    path = tmp_path / "a.png"
    export(diagram, path, ExportOptions(dpi=dpi))
    image = QImage(str(path))
    area = rendering_for(diagram, ExportOptions()).area
    assert image.width() == round(area.width / 25.4 * dpi)
    assert image.height() == round(area.height / 25.4 * dpi)
    assert image.dotsPerMeterX() == round(dpi / 25.4 * 1000)


@pytest.mark.parametrize(("transparent", "alpha"), [(False, 255), (True, 0)])
def test_png_background_and_content(tmp_path: Path, transparent: bool, alpha: int) -> None:
    path = tmp_path / "a.png"
    export(isosceles_find_x(), path, ExportOptions(transparent=transparent))
    image = QImage(str(path))
    assert image.pixelColor(0, 0).alpha() == alpha
    dark = sum(
        1
        for x in range(0, image.width(), 3)
        for y in range(0, image.height(), 3)
        if image.pixelColor(x, y).alpha() > 128 and image.pixelColor(x, y).lightness() < 80
    )
    assert dark > 100


@pytest.mark.parametrize("name", list(SAMPLES))
def test_pdf_page_is_the_size_of_the_drawing(tmp_path: Path, name: str) -> None:
    path = tmp_path / "a.pdf"
    export(SAMPLES[name](), path, ExportOptions(format=Format.PDF))
    data = path.read_bytes()
    assert data.startswith(b"%PDF")
    box = re.search(rb"/MediaBox \[0 0 ([\d.]+) ([\d.]+)\]", data)
    assert box is not None
    area = rendering_for(SAMPLES[name](), ExportOptions()).area
    assert float(box[1]) == pytest.approx(area.width * POINTS_PER_MM, abs=1.5)
    assert float(box[2]) == pytest.approx(area.height * POINTS_PER_MM, abs=1.5)
    assert b"/Subtype /Image" not in data  # vector, not a picture of the drawing


def test_svg_export_is_the_renderer_output(tmp_path: Path) -> None:
    path = tmp_path / "a.svg"
    options = ExportOptions(format=Format.SVG, margin=0)
    export(isosceles_find_x(), path, options)
    assert path.read_text(encoding="utf-8") == rendering_for(isosceles_find_x(), options).svg


@pytest.mark.parametrize("width", [60.0, 90.0, 160.0])
@pytest.mark.parametrize("name", ["isosceles_find_x", "right_with_altitude"])
def test_fixed_width_is_exact_and_keeps_text_size(name: str, width: float) -> None:
    natural = rendering_for(SAMPLES[name](), ExportOptions())
    sized = rendering_for(SAMPLES[name](), ExportOptions(width=width))
    assert sized.area.width == pytest.approx(width)

    def heights(items: tuple[object, ...]) -> list[float]:
        return sorted(i.shape.top - i.shape.bottom for i in items if isinstance(i, Text))

    assert heights(sized.items) == pytest.approx(heights(natural.items))


def test_resizing_does_not_change_the_numbers_on_the_diagram() -> None:
    def glyphs(width: float | None) -> list[int]:
        items = rendering_for(right_with_altitude(), ExportOptions(width=width)).items
        return [len(i.shape.glyphs) for i in items if isinstance(i, Text)]

    diagram = right_with_altitude()
    before = polygon(diagram).points
    rendering_for(diagram, ExportOptions(width=150))
    assert polygon(diagram).points == before
    assert glyphs(150) == glyphs(None)
    paths = [
        re.findall(r' d="(M[\d ].*?)"', rendering_for(diagram, ExportOptions(width=w)).svg)
        for w in (None, 150)
    ]
    assert len(paths[0]) == len(paths[1])


@pytest.mark.parametrize("width", [5.0, 100_000.0])
def test_impossible_width_is_explained(width: float) -> None:
    with pytest.raises(ValueError, match="mm"):
        rendering_for(isosceles_find_x(), ExportOptions(width=width))


def test_selection_only_and_empty_diagram() -> None:
    both = SAMPLES["constructions"]()
    one = rendering_for(both, ExportOptions(shape_id="shape2"))
    assert one.area.width < rendering_for(both, ExportOptions()).area.width
    assert only_shape(right_with_altitude(), "shape1").notes == []
    with pytest.raises(ValueError, match="nothing"):
        rendering_for(Diagram(), ExportOptions())


def test_clipboard_offers_bitmap_png_and_svg() -> None:
    data = clipboard_data(isosceles_find_x(), ExportOptions())
    assert data.hasImage()
    assert bytes(data.data("image/png").data()).startswith(b"\x89PNG")
    assert bytes(data.data("image/svg+xml").data()).startswith(b"<svg")


def test_too_many_pixels_is_refused(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="too large"):
        export(isosceles_find_x(), tmp_path / "a.png", ExportOptions(dpi=60_000))
