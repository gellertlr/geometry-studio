"""Left-hand gallery: click a thumbnail to add that shape."""

from collections.abc import Callable
from functools import partial

from PySide6.QtCore import QByteArray, QRectF, QSize, Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QAbstractItemView, QListWidget, QListWidgetItem, QWidget

from geostudio.model.document import Diagram
from geostudio.model.factory import (
    new_circle,
    new_quadrilateral,
    new_regular_polygon,
    new_triangle,
    next_letters,
)
from geostudio.model.shapes import (
    MAX_REGULAR_SIDES,
    MIN_REGULAR_SIDES,
    POLYGON_NAMES,
    Circle,
    ElementKind,
    QuadKind,
    Shape,
    TriangleKind,
)
from geostudio.render.style import Style
from geostudio.render.svg import render
from geostudio.ui.circle_panel import ELEMENT_NAMES
from geostudio.ui.editor import Editor
from geostudio.ui.polygon_panel import QUAD_NAMES, TRIANGLE_NAMES

THUMBNAIL = QSize(72, 56)

# Given an id and the letters in use, makes the shape.
Maker = Callable[[str, set[str]], Shape]


def _triangle(kind: TriangleKind, shape_id: str, used: set[str]) -> Shape:
    return new_triangle(shape_id, kind, next_letters(used, 3))


def _quadrilateral(kind: QuadKind, shape_id: str, used: set[str]) -> Shape:
    return new_quadrilateral(shape_id, kind, next_letters(used, 4))


def _polygon(sides: int, shape_id: str, used: set[str]) -> Shape:
    return new_regular_polygon(shape_id, sides, next_letters(used, sides))


def _circle(kind: ElementKind | None, shape_id: str, used: set[str]) -> Shape:
    return new_circle(shape_id, *([kind] if kind else []), used=used)


def catalogue() -> list[tuple[str, list[tuple[str, Maker]]]]:
    """(group title, [(shape title, maker)])."""
    circles: list[tuple[str, Maker]] = [("Circle", partial(_circle, None))]
    circles += [(title, partial(_circle, kind)) for kind, title in ELEMENT_NAMES.items()]
    return [
        ("Triangles", [(t, partial(_triangle, k)) for k, t in TRIANGLE_NAMES.items()]),
        (
            "Quadrilaterals",
            [
                (t.replace(" quadrilateral", ""), partial(_quadrilateral, k))
                for k, t in QUAD_NAMES.items()
            ],
        ),
        (
            "Polygons",
            [
                (POLYGON_NAMES[n], partial(_polygon, n))
                for n in range(MIN_REGULAR_SIDES, MAX_REGULAR_SIDES + 1)
            ],
        ),
        ("Circles", circles),
    ]


def thumbnail(make: Maker) -> QIcon:
    """A small unlabelled picture of a shape, drawn by the real renderer."""
    shape = make("thumb", set())
    if isinstance(shape, Circle):
        shape.centre_mark.label = ""
        for element in shape.elements:
            for mark in element.points:
                mark.label = ""
    else:
        for mark in shape.vertices:
            mark.label = ""
    style = Style(line_width=1.1, right_angle_size=6.0, dot_radius=1.4)
    rendering = render(Diagram([shape]), style, margin=2)
    renderer = QSvgRenderer(QByteArray(rendering.svg.encode()))
    pixmap = QPixmap(THUMBNAIL)
    pixmap.fill(Qt.GlobalColor.white)
    scale = min(
        THUMBNAIL.width() / rendering.area.width, THUMBNAIL.height() / rendering.area.height
    )
    width, height = rendering.area.width * scale, rendering.area.height * scale
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    renderer.render(
        painter,
        QRectF((THUMBNAIL.width() - width) / 2, (THUMBNAIL.height() - height) / 2, width, height),
    )
    painter.end()
    return QIcon(pixmap)


class ShapeGallery(QListWidget):
    """Shapes that can be added, under group headings."""

    def __init__(self, editor: Editor, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.editor = editor
        self._makers: dict[str, Maker] = {}
        self.setIconSize(THUMBNAIL)
        self.setFixedWidth(230)
        self.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        for group, entries in catalogue():
            heading = QListWidgetItem(group)
            heading.setFlags(Qt.ItemFlag.NoItemFlags)
            font = heading.font()
            font.setBold(True)
            heading.setFont(font)
            self.addItem(heading)
            for title, make in entries:
                entry = QListWidgetItem(thumbnail(make), title)
                key = f"{group}/{title}"
                entry.setData(Qt.ItemDataRole.UserRole, key)
                self._makers[key] = make
                self.addItem(entry)
        self.itemClicked.connect(self.add)

    def entry(self, key: str) -> QListWidgetItem:
        """The item for "Group/Title"."""
        for row in range(self.count()):
            if self.item(row).data(Qt.ItemDataRole.UserRole) == key:
                return self.item(row)
        raise KeyError(key)

    def add(self, item: QListWidgetItem) -> None:
        """Add the shape an item stands for."""
        key = item.data(Qt.ItemDataRole.UserRole)
        if key:
            self.editor.add_shape(self._makers[key])
