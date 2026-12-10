"""Shared test setup."""

import os
from collections.abc import Iterator
from typing import Any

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


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line(
        "markers",
        "themed: the test file needs the real colour theme (the stylesheet makes windows slow)",
    )


class _SharedWindow:
    """One MainWindow kept for a whole test file, so its set-up cost is paid once."""

    window: Any = None


@pytest.fixture(scope="module")
def _shared(request: pytest.FixtureRequest) -> Iterator[_SharedWindow]:
    """Holds the file's window. Files marked `themed` get the real stylesheet, others none."""
    from PySide6.QtWidgets import QApplication

    from geostudio.app import create_application
    from geostudio.ui.theme import apply_theme

    app = create_application([])
    assert isinstance(app, QApplication)
    themed = request.node.get_closest_marker("themed") is not None
    if themed:
        apply_theme(app, "light")
    else:
        app.setStyleSheet("")
    holder = _SharedWindow()
    yield holder
    if holder.window is not None:
        holder.window.confirm_discard = lambda: True
        holder.window.close()
    if themed:
        app.setStyleSheet("")


def _fresh_window() -> Any:
    from geostudio.ui.main_window import MainWindow

    window = MainWindow()
    window.resize(1366, 768)
    window.show()
    return window


def _reset(window: Any) -> None:
    """Put a used window back to the state of a new one."""
    from PySide6.QtWidgets import QApplication

    from geostudio.io.export import ExportOptions
    from geostudio.io.project import Project
    from geostudio.model.document import Diagram
    from geostudio.render.style import EXAM

    window.__dict__.pop("confirm_discard", None)  # a test may have replaced it
    for popup in QApplication.topLevelWidgets():
        if popup is not window and popup.isVisible():
            popup.close()
    window.editor.load(Project(Diagram(), EXAM, "Exam (black & white)"))
    window.export_options = ExportOptions()
    window.grid_action.setChecked(False)
    window.snap_action.setChecked(True)
    window.tour = None
    window.panel.setVisible(False)
    window.resize(1366, 768)
    window.canvas.reset_interaction()


@pytest.fixture
def window(_shared: _SharedWindow) -> Iterator[Any]:
    """A main window in its start state. It is shared by the tests of one file and reset."""
    from PySide6.QtWidgets import QApplication

    from geostudio.i18n import language, set_language

    old = _shared.window
    if old is not None and (old._replaced or language() != "en" or not old.isVisible()):
        old.confirm_discard = lambda: True
        old.close()
        old = None
    set_language("en")
    if old is None:
        old = _shared.window = _fresh_window()
    else:
        _reset(old)
    QApplication.processEvents()
    yield old
    QApplication.processEvents()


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
