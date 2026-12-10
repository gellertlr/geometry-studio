"""Fusion, with forms that put a long label above its field when the row is too narrow.

A narrow side panel then never needs sideways scrolling, whatever the language.
"""

from PySide6.QtWidgets import (
    QFormLayout,
    QProxyStyle,
    QStyle,
    QStyleHintReturn,
    QStyleOption,
    QWidget,
)


class PanelStyle(QProxyStyle):
    """Fusion with wrapping form rows."""

    def __init__(self) -> None:
        super().__init__("Fusion")

    def styleHint(  # noqa: N802
        self,
        hint: QStyle.StyleHint,
        option: QStyleOption | None = None,
        widget: QWidget | None = None,
        returnData: QStyleHintReturn | None = None,  # noqa: N803
    ) -> int:
        """Ask forms to wrap long rows and to let their fields grow."""
        if hint == QStyle.StyleHint.SH_FormLayoutWrapPolicy:
            return int(QFormLayout.RowWrapPolicy.WrapLongRows.value)
        if hint == QStyle.StyleHint.SH_FormLayoutFieldGrowthPolicy:
            return int(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow.value)
        return super().styleHint(hint, option, widget, returnData)
