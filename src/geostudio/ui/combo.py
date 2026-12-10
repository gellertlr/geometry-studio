"""A drop-down that shows all its choices as a plain list."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QComboBox, QWidget

# Up to this many choices are shown at once, without scroll arrows; a longer list gets a
# scroll bar.
MOST_SHOWN = 15


class Combo(QComboBox):
    """A `QComboBox` whose pop-up is a full list, scrolling with a bar only if very long."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setMaxVisibleItems(MOST_SHOWN)
        # The box may shrink to fit a narrow panel (long choices are cut short in the box
        # itself); the pop-up below is still wide enough to read every choice in full.
        self.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.setMinimumContentsLength(8)

    def showPopup(self) -> None:  # noqa: N802
        """Open the list, tall enough for every choice when there are not too many.

        Qt can leave the list a few pixels too short and then shows scroll arrows for the
        difference, so the list is grown until nothing needs scrolling.
        """
        view = self.view()
        widest = view.sizeHintForColumn(0) + 2 * view.frameWidth() + 28
        view.setMinimumWidth(max(self.width(), widest))
        super().showPopup()
        window = view.window()
        # The little arrow strips Qt adds above and below a long list: the scroll bar does
        # that job, so they are given no height.
        for child in window.findChildren(QWidget):
            if child.metaObject().className() == "QComboBoxPrivateScroller":
                child.setFixedHeight(0)
        shown = min(self.count(), MOST_SHOWN)
        if window is view:
            return
        long = self.count() > MOST_SHOWN
        policy = (
            Qt.ScrollBarPolicy.ScrollBarAsNeeded if long else Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        view.setVerticalScrollBarPolicy(policy)
        if long:
            # A long list is cut to a comfortable height and scrolls with its scroll bar.
            rows = sum(view.sizeHintForRow(row) for row in range(shown))
            height = rows + 2 * view.frameWidth() + (window.height() - view.height())
            window.resize(window.width(), min(window.height(), height))
            return
        wanted = sum(view.sizeHintForRow(row) for row in range(shown)) + 2 * view.frameWidth()
        missing = wanted - view.height()
        if missing > 0:
            window.resize(window.width(), window.height() + missing + 12)
