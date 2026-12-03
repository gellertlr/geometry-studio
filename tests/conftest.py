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


_exit_status = 0


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    """Remember how the run went, for `pytest_unconfigure`."""
    global _exit_status
    _exit_status = int(exitstatus)


@pytest.hookimpl(trylast=True)
def pytest_unconfigure(config: pytest.Config) -> None:
    """Leave without Qt's shutdown, which crashes on some machines after a clean run.

    On GitHub's Ubuntu runners the process died with a segmentation fault (exit 139) after every
    test had passed. Everything has been reported by this point, so the process ends here with
    the real result instead. Skipped under coverage, which still has data to write.
    """
    import sys

    from PySide6.QtWidgets import QApplication

    if QApplication.instance() is None or config.pluginmanager.hasplugin("_cov"):
        return
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(_exit_status)
