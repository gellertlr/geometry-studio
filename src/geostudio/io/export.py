"""SVG, PNG, PDF and clipboard output, all made from the renderer's SVG."""

from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QMarginsF, QMimeData, QRectF, QSizeF, Qt
from PySide6.QtGui import QImage, QPageSize, QPainter, QPdfWriter
from PySide6.QtSvg import QSvgRenderer

from geostudio.model.document import Diagram
from geostudio.render.sizing import only_shape, render_for_export
from geostudio.render.style import EXAM, Style
from geostudio.render.svg import DEFAULT_MARGIN, Rendering

MM_PER_INCH = 25.4
PNG_DPI_CHOICES = (150, 300, 600)
MAX_PIXELS = 20_000


class Format(StrEnum):
    """Export file type."""

    PNG = "png"
    SVG = "svg"
    PDF = "pdf"


@dataclass
class ExportOptions:
    """Choices made in the export dialog."""

    format: Format = Format.PNG
    dpi: int = 300
    transparent: bool = False
    margin: float = DEFAULT_MARGIN
    width: float | None = None  # fixed output width in mm
    shape_id: str | None = None  # export only this shape


def rendering_for(diagram: Diagram, options: ExportOptions, style: Style = EXAM) -> Rendering:
    """The cropped SVG that the options ask for."""
    if options.shape_id is not None:
        diagram = only_shape(diagram, options.shape_id)
    if not diagram.shapes and not any(note.text for note in diagram.notes):
        raise ValueError("There is nothing to export yet.")
    return render_for_export(diagram, style, options.margin, options.width)


def _svg_renderer(rendering: Rendering) -> QSvgRenderer:
    renderer = QSvgRenderer(QByteArray(rendering.svg.encode()))
    if not renderer.isValid():
        raise RuntimeError("Qt could not read the generated SVG.")
    return renderer


def to_image(rendering: Rendering, dpi: int, transparent: bool = False) -> QImage:
    """Raster image at `dpi`, tagged so that it pastes at its true printed size."""
    width = max(1, round(rendering.area.width / MM_PER_INCH * dpi))
    height = max(1, round(rendering.area.height / MM_PER_INCH * dpi))
    if max(width, height) > MAX_PIXELS:
        raise ValueError("The picture is too large at this DPI. Choose a lower DPI.")
    image = QImage(width, height, QImage.Format.Format_ARGB32_Premultiplied)
    if image.isNull():
        raise ValueError("There is not enough memory for a picture this large.")
    image.fill(Qt.GlobalColor.transparent if transparent else Qt.GlobalColor.white)
    dots_per_metre = round(dpi / MM_PER_INCH * 1000)
    image.setDotsPerMeterX(dots_per_metre)
    image.setDotsPerMeterY(dots_per_metre)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    _svg_renderer(rendering).render(painter, QRectF(0, 0, width, height))
    painter.end()
    return image


def png_bytes(image: QImage) -> bytes:
    """The image encoded as PNG."""
    data = QByteArray()
    buffer = QBuffer(data)
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    if not image.save(buffer, "PNG"):  # type: ignore[call-overload]
        raise RuntimeError("Qt could not encode the PNG.")
    return bytes(data.data())


def write_pdf(rendering: Rendering, path: Path) -> None:
    """A one-page vector PDF exactly the size of the drawing."""
    # Fail with a clear message before Qt is given a path it cannot open.
    path.write_bytes(b"")
    writer = QPdfWriter(str(path))
    writer.setCreator("Geometry Studio")
    writer.setResolution(1200)
    size = QSizeF(rendering.area.width, rendering.area.height)
    writer.setPageSize(
        QPageSize(size, QPageSize.Unit.Millimeter, "", QPageSize.SizeMatchPolicy.ExactMatch)
    )
    writer.setPageMargins(QMarginsF(0, 0, 0, 0))
    painter = QPainter(writer)
    if not painter.isActive():
        raise OSError(f"Could not write {path}")
    full_page = QRectF(
        0,
        0,
        rendering.area.width / MM_PER_INCH * 1200,
        rendering.area.height / MM_PER_INCH * 1200,
    )
    _svg_renderer(rendering).render(painter, full_page)
    painter.end()


def export(diagram: Diagram, path: Path, options: ExportOptions, style: Style = EXAM) -> None:
    """Write the diagram to `path` in the chosen format."""
    rendering = rendering_for(diagram, options, style)
    if options.format == Format.SVG:
        path.write_text(rendering.svg, encoding="utf-8", newline="\n")
    elif options.format == Format.PDF:
        write_pdf(rendering, path)
    else:
        path.write_bytes(png_bytes(to_image(rendering, options.dpi, options.transparent)))


def clipboard_data(diagram: Diagram, options: ExportOptions, style: Style = EXAM) -> QMimeData:
    """The picture in the forms word processors look for: bitmap, PNG and SVG."""
    rendering = rendering_for(diagram, options, style)
    image = to_image(rendering, options.dpi, options.transparent)
    data = QMimeData()
    data.setImageData(image)
    data.setData("image/png", QByteArray(png_bytes(image)))
    data.setData("image/svg+xml", QByteArray(rendering.svg.encode()))
    return data
