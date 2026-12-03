"""Smoke tests for the application shell."""

from pathlib import Path

import pytest

from geostudio.app import create_application
from geostudio.ui.main_window import MainWindow


def test_main_window_opens() -> None:
    app = create_application([])
    window = MainWindow()
    window.show()
    app.processEvents()

    assert window.isVisible()
    assert window.windowTitle() == "Untitled - Geometry Studio"

    window.close()


def test_self_test_renders_a_png(tmp_path: Path) -> None:
    from geostudio.app import main

    output = tmp_path / "check.png"
    assert main(["--self-test", str(output)]) == 0
    assert output.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


def test_version_flag(capsys: pytest.CaptureFixture[str]) -> None:
    from geostudio import __version__
    from geostudio.app import main

    assert main(["--version"]) == 0
    assert __version__ in capsys.readouterr().out


def test_app_icon_has_every_size() -> None:
    from geostudio.ui.app_icon import app_icon, icon_image

    create_application([])
    assert icon_image(64).width() == 64
    assert len(app_icon().availableSizes()) >= 5
