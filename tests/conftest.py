"""Shared test setup."""

import os
from collections.abc import Iterator

import pytest

# Run Qt without a display. This must be set before any QApplication is created.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--update-golden", action="store_true", help="rewrite the golden SVG files in tests/golden"
    )


@pytest.fixture(autouse=True)
def no_modal_boxes(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Message boxes would wait for a click. Answer "Discard" and record what was asked."""
    from PySide6.QtWidgets import QMessageBox

    asked: list[str] = []

    def answer(box: QMessageBox) -> int:
        asked.append(box.text())
        return int(QMessageBox.StandardButton.Discard)

    monkeypatch.setattr(QMessageBox, "exec", answer)
    return asked


@pytest.fixture(scope="session", autouse=True)
def tear_down_qt() -> Iterator[None]:
    """Delete every window before the interpreter exits.

    Qt objects that outlive the QApplication can crash the process during shutdown, after all
    the tests have passed, so the windows are deleted here while the application still exists.
    """
    yield
    import gc

    from PySide6.QtCore import QCoreApplication, QEvent
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance()
    if app is None:
        return
    for widget in QApplication.topLevelWidgets():
        widget.deleteLater()  # not close(): that would ask about unsaved changes
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    app.processEvents()
    gc.collect()
    app.processEvents()
