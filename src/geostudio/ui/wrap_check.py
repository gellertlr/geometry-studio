"""A check box whose text wraps onto more lines when the panel is narrow."""

from PySide6.QtCore import QRect, QSize, Qt
from PySide6.QtGui import QPaintEvent, QPalette
from PySide6.QtWidgets import (
    QCheckBox,
    QSizePolicy,
    QStyle,
    QStyleOptionButton,
    QStylePainter,
    QWidget,
)


class WrapCheckBox(QCheckBox):
    """A `QCheckBox` that never forces its panel wider: long text goes onto a second line."""

    def __init__(self, text: str = "", parent: QWidget | None = None) -> None:
        super().__init__(text, parent)
        policy = QSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Minimum)
        policy.setHeightForWidth(True)
        self.setSizePolicy(policy)

    def _narrowest_text(self) -> int:
        """The width of the longest single word: the text cannot wrap tighter than that."""
        metrics = self.fontMetrics()
        words = self.text().split() or [""]
        return max(metrics.horizontalAdvance(word) for word in words) + 2

    def _option(self) -> QStyleOptionButton:
        option = QStyleOptionButton()
        self.initStyleOption(option)
        option.text = ""  # the indicator only: the text is drawn here, wrapped
        return option

    def _text_rect(self, width: int, height: int) -> QRect:
        option = self._option()
        option.rect = QRect(0, 0, width, height)
        return self.style().subElementRect(QStyle.SubElement.SE_CheckBoxContents, option, self)

    def hasHeightForWidth(self) -> bool:  # noqa: N802
        return True

    def heightForWidth(self, width: int) -> int:  # noqa: N802
        base = super().sizeHint().height()
        room = max(self._narrowest_text(), self._text_rect(width, base).width())
        wrapped = self.fontMetrics().boundingRect(
            QRect(0, 0, room, 10000), int(Qt.TextFlag.TextWordWrap), self.text()
        )
        return max(base, wrapped.height() + 6)

    def minimumSizeHint(self) -> QSize:  # noqa: N802
        base = super().sizeHint()
        indent = self._text_rect(base.width(), base.height()).left()
        return QSize(indent + self._narrowest_text(), base.height())

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        painter = QStylePainter(self)
        option = self._option()
        painter.drawControl(QStyle.ControlElement.CE_CheckBox, option)
        area = self._text_rect(self.width(), self.height())
        painter.setPen(
            self.palette().color(
                QPalette.ColorGroup.Normal if self.isEnabled() else QPalette.ColorGroup.Disabled,
                QPalette.ColorRole.WindowText,
            )
        )
        painter.drawText(
            area, int(Qt.TextFlag.TextWordWrap | Qt.AlignmentFlag.AlignVCenter), self.text()
        )
