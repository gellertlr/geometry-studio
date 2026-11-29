"""Left-hand gallery: click a thumbnail to add that shape."""

from PySide6.QtCore import QByteArray, QRectF, QSize, Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QAbstractItemView, QListWidget, QListWidgetItem, QWidget

from geostudio.model.document import Diagram
from geostudio.model.factory import new_triangle
from geostudio.model.shapes import TriangleKind
from geostudio.render.style import Style
from geostudio.render.svg import render
from geostudio.ui.editor import Editor
from geostudio.ui.property_panel import KIND_NAMES

THUMBNAIL = QSize(72, 56)


def thumbnail(kind: TriangleKind) -> QIcon:
    """A small unlabelled picture of a triangle type, drawn by the real renderer."""
    triangle = new_triangle("thumb", kind, ["", "", ""])
    rendering = render(Diagram([triangle]), Style(line_width=1.1, right_angle_size=6.0), margin=3)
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
        self.setIconSize(THUMBNAIL)
        self.setFixedWidth(230)
        self.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        heading = QListWidgetItem("Triangles")
        heading.setFlags(Qt.ItemFlag.NoItemFlags)
        self.addItem(heading)
        for kind, title in KIND_NAMES.items():
            item = QListWidgetItem(thumbnail(kind), title)
            item.setData(Qt.ItemDataRole.UserRole, kind.value)
            self.addItem(item)
        self.itemClicked.connect(self.add)

    def add(self, item: QListWidgetItem) -> None:
        """Add the shape an item stands for."""
        value = item.data(Qt.ItemDataRole.UserRole)
        if value:
            self.editor.add_triangle(TriangleKind(value))
