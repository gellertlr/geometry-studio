"""A short guided tour: dims the window, outlines one part at a time and explains it."""

from collections.abc import Callable
from dataclasses import dataclass

from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import QColor, QKeyEvent, QPainter, QPainterPath, QPaintEvent, QPen
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from geostudio.i18n import tr

PADDING = 8  # pixels around the outlined part


@dataclass(frozen=True)
class Step:
    """One stop on the tour. `target` finds the widget to outline when the step is shown."""

    title: str
    text: str
    target: Callable[[], QWidget | None]


class Tour(QWidget):
    """Covers its parent while a tour runs. `finished` fires when it ends, however it ends."""

    finished = Signal()

    def __init__(self, parent: QWidget, steps: list[Step]) -> None:
        super().__init__(parent)
        self.steps = steps
        self.number = 0
        self.setGeometry(parent.rect())
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

        self.card = QFrame(self)
        self.card.setObjectName("card")
        self.card.setFixedWidth(340)
        layout = QVBoxLayout(self.card)
        layout.setContentsMargins(20, 16, 20, 16)
        layout.setSpacing(8)
        self.progress = QLabel()
        self.progress.setObjectName("hint")
        self.title = QLabel()
        self.body = QLabel()
        self.body.setWordWrap(True)
        layout.addWidget(self.progress)
        layout.addWidget(self.title)
        layout.addWidget(self.body)
        row = QHBoxLayout()
        self.skip = QPushButton(tr("Skip tour"))
        self.back = QPushButton(tr("Back"))
        self.next = QPushButton("Next")
        self.next.setObjectName("primary")
        self.skip.clicked.connect(lambda _=False: self.end())
        self.back.clicked.connect(lambda _=False: self.go(self.number - 1))
        self.next.clicked.connect(lambda _=False: self.advance())
        row.addWidget(self.skip)
        row.addStretch()
        row.addWidget(self.back)
        row.addWidget(self.next)
        layout.addLayout(row)
        self.hole = QRectF()
        parent.installEventFilter(self)
        self.go(0)
        self.show()
        self.raise_()
        self.setFocus()

    def eventFilter(self, watched: object, event: object) -> bool:  # noqa: N802
        from PySide6.QtCore import QEvent

        if isinstance(event, QEvent) and event.type() == QEvent.Type.Resize:
            parent = self.parentWidget()
            if parent is not None:
                self.setGeometry(parent.rect())
                self.go(self.number)
        return False

    def go(self, number: int) -> None:
        """Show step `number`."""
        self.number = max(0, min(number, len(self.steps) - 1))
        step = self.steps[self.number]
        self.progress.setText(tr(f"Step {self.number + 1} of {len(self.steps)}"))
        self.title.setText(f"<span style='font-size:14pt; font-weight:600'>{tr(step.title)}</span>")
        self.body.setText(tr(step.text))
        self.back.setVisible(self.number > 0)
        last = self.number == len(self.steps) - 1
        self.next.setText(tr("Done" if last else "Next"))
        self.skip.setVisible(not last)
        self.card.adjustSize()
        self.hole = self._rect_of(step.target())
        self._place_card()
        self.update()

    def advance(self) -> None:
        """Next step, or finish after the last."""
        if self.number >= len(self.steps) - 1:
            self.end()
        else:
            self.go(self.number + 1)

    def end(self) -> None:
        """Close the tour."""
        parent = self.parentWidget()
        if parent is not None:
            parent.removeEventFilter(self)
        self.hide()
        self.deleteLater()
        self.finished.emit()

    def _rect_of(self, widget: QWidget | None) -> QRectF:
        if widget is None or not widget.isVisible():
            return QRectF()
        parent = self.parentWidget()
        if parent is None:
            return QRectF()
        top_left = widget.mapTo(parent, widget.rect().topLeft())
        box = QRectF(top_left.x(), top_left.y(), widget.width(), widget.height())
        return box.adjusted(-PADDING / 2, -PADDING / 2, PADDING / 2, PADDING / 2)

    def _place_card(self) -> None:
        """Beside the outlined part where there is room, otherwise centred."""
        card = self.card.size()
        if self.hole.isEmpty():
            self.card.move((self.width() - card.width()) // 2, (self.height() - card.height()) // 2)
            return
        if self.hole.right() + 16 + card.width() < self.width():
            x = self.hole.right() + 16
        elif self.hole.left() - 16 - card.width() > 0:
            x = self.hole.left() - 16 - card.width()
        else:
            x = (self.width() - card.width()) / 2
        y = self.hole.top() if self.hole.height() < self.height() / 2 else self.hole.top() + 60
        if self.hole.height() < 90 and self.hole.top() < 150:
            # A button on the toolbar: put the card underneath it.
            x = min(
                max(12, self.hole.center().x() - card.width() / 2), self.width() - card.width() - 12
            )
            y = self.hole.bottom() + 14
        y = min(max(12, y), self.height() - card.height() - 12)
        self.card.move(int(x), int(y))

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        dim = QPainterPath()
        dim.addRect(QRectF(self.rect()))
        if not self.hole.isEmpty():
            cut = QPainterPath()
            cut.addRoundedRect(self.hole, 10, 10)
            dim = dim.subtracted(cut)
        painter.fillPath(dim, QColor(20, 24, 36, 150))
        if not self.hole.isEmpty():
            painter.setPen(QPen(QColor("#ffffff"), 2))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(self.hole, 10, 10)

    def mousePressEvent(self, event: object) -> None:  # noqa: N802
        """Clicks on the dimmed window do nothing."""

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802
        key = event.key()
        if key == Qt.Key.Key_Escape:
            self.end()
        elif key in (Qt.Key.Key_Right, Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.advance()
        elif key == Qt.Key.Key_Left:
            self.go(self.number - 1)
