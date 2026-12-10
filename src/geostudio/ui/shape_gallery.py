"""Left-hand gallery: click a thumbnail to add that shape."""

from collections.abc import Callable
from functools import partial

from PySide6.QtCore import QByteArray, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (
    QAbstractItemView,
    QLabel,
    QLineEdit,
    QListView,
    QListWidget,
    QListWidgetItem,
    QVBoxLayout,
    QWidget,
)

from geostudio.model.document import Diagram, point_marks
from geostudio.model.factory import (
    new_angle,
    new_angle_setup,
    new_circle,
    new_line,
    new_parallels,
    new_quadrilateral,
    new_regular_polygon,
    new_triangle,
    next_letters,
)
from geostudio.model.lines import PAIR_NAMES, PairKind
from geostudio.model.shapes import (
    MAX_REGULAR_SIDES,
    MIN_REGULAR_SIDES,
    POLYGON_NAMES,
    AngleSetupKind,
    AngleType,
    ElementKind,
    LineKind,
    QuadKind,
    Shape,
    TriangleKind,
)
from geostudio.render.style import Style
from geostudio.render.svg import render
from geostudio.ui.circle_panel import ELEMENT_NAMES
from geostudio.ui.editor import Editor
from geostudio.ui.line_panel import LINE_NAMES, SETUP_NAMES
from geostudio.ui.polygon_panel import QUAD_NAMES, TRIANGLE_NAMES
from geostudio.ui.theme import current

THUMBNAIL = QSize(72, 56)
TONE_ROLE = Qt.ItemDataRole.UserRole + 1
GROUP_TONES = {
    "Triangles": "teal",
    "Quadrilaterals": "violet",
    "Polygons": "green",
    "Circles": "amber",
    "Lines & Angles": "rose",
}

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


def _angle(angle_type: AngleType, shape_id: str, used: set[str]) -> Shape:
    return new_angle(shape_id, angle_type, used)


def _setup(kind: AngleSetupKind, shape_id: str, used: set[str]) -> Shape:
    return new_angle_setup(shape_id, kind, used)


def _parallels(count: int, pair: PairKind | None, shape_id: str, used: set[str]) -> Shape:
    return new_parallels(shape_id, count, pair, used)


def _line(kind: LineKind, shape_id: str, used: set[str]) -> Shape:
    return new_line(shape_id, kind, used)


def _lines_and_angles() -> list[tuple[str, Maker]]:
    entries: list[tuple[str, Maker]] = [("Angle", partial(_angle, AngleType.ACUTE))]
    entries += [(title, partial(_setup, kind)) for kind, title in SETUP_NAMES.items()]
    entries += [
        ("Parallel lines", partial(_parallels, 2, None)),
        ("Three parallel lines", partial(_parallels, 3, None)),
    ]
    entries += [(title, partial(_parallels, 2, kind)) for kind, title in PAIR_NAMES.items()]
    entries += [(title, partial(_line, kind)) for kind, title in LINE_NAMES.items()]
    return entries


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
        ("Lines & Angles", _lines_and_angles()),
    ]


def thumbnail(make: Maker) -> QIcon:
    """A small unlabelled picture of a shape, drawn by the real renderer."""
    shape = make("thumb", set())
    for mark in point_marks(shape):
        mark.label = ""
    for angle in getattr(shape, "angles", []):
        angle.label = ""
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
        self.setFixedWidth(250)
        self.setWordWrap(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setResizeMode(QListView.ResizeMode.Adjust)
        self.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        for group, entries in catalogue():
            heading = QListWidgetItem(group)
            heading.setFlags(Qt.ItemFlag.NoItemFlags)
            font = heading.font()
            font.setBold(True)
            heading.setFont(font)
            heading.setData(TONE_ROLE, GROUP_TONES.get(group, "teal"))
            heading.setForeground(QColor(current().tone(GROUP_TONES.get(group, "teal"))))
            self.addItem(heading)
            for title, make in entries:
                entry = QListWidgetItem(thumbnail(make), title)
                key = f"{group}/{title}"
                entry.setData(Qt.ItemDataRole.UserRole, key)
                self._makers[key] = make
                self.addItem(entry)
        self.itemClicked.connect(self.add)

    def recolour(self) -> None:
        """Repaint the group headings in the colours of the current theme."""
        for row in range(self.count()):
            tone = self.item(row).data(TONE_ROLE)
            if tone:
                self.item(row).setForeground(QColor(current().tone(str(tone))))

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

    def filter(self, text: str) -> None:
        """Show only the shapes whose name contains `text`, with headings that still have any."""
        words = text.lower().split()
        heading: QListWidgetItem | None = None
        shown_under_heading = False
        for row in range(self.count()):
            item = self.item(row)
            if not item.data(Qt.ItemDataRole.UserRole):  # a group heading
                if heading is not None:
                    heading.setHidden(not shown_under_heading and bool(words))
                heading, shown_under_heading = item, False
                continue
            haystack = f"{item.text()} {item.data(Qt.ItemDataRole.UserRole)}".lower()
            visible = all(word in haystack for word in words)
            item.setHidden(not visible)
            shown_under_heading = shown_under_heading or visible
        if heading is not None:
            heading.setHidden(not shown_under_heading and bool(words))


class GalleryPanel(QWidget):
    """The shape list with a title and a search box above it."""

    def __init__(self, gallery: ShapeGallery, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setFixedWidth(gallery.width() or 250)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        top = QWidget()
        top_layout = QVBoxLayout(top)
        top_layout.setContentsMargins(14, 14, 14, 10)
        title = QLabel("<span style='font-size:13pt; font-weight:600'>Add a shape</span>")
        top_layout.addWidget(title)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search, e.g. parallel")
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(gallery.filter)
        top_layout.addWidget(self.search)
        layout.addWidget(top)
        layout.addWidget(gallery, 1)
