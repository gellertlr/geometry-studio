"""Take the pictures used in the README. Run: uv run python scripts/screenshots.py"""

import os
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from geostudio.app import create_application  # noqa: E402
from geostudio.model.templates import TEMPLATES  # noqa: E402
from geostudio.ui.main_window import MainWindow  # noqa: E402
from geostudio.ui.theme import apply_theme  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "docs" / "screenshots"


def shoot(mode: str, name: str, template: str | None, section: str = "") -> None:
    """Open a fresh window in a colour scheme, optionally on a template, and save it."""
    app = create_application([])
    apply_theme(app, mode)
    window = MainWindow(presets_path=Path(tempfile.mkdtemp()) / "presets.json")
    window.resize(1366, 768)
    window.show()
    app.processEvents()
    window.appearance_box.setCurrentIndex(window.appearance_box.findData(mode))
    if template:
        window.new_from_template(TEMPLATES[template])
        shape = window.editor.diagram.shapes[0]
        window.editor.select(shape.id)
        if section:
            window.editor.focus_part.emit(section)
        app.processEvents()
        app.processEvents()
    window.grab().save(str(OUT / name))
    window.confirm_discard = lambda: True  # type: ignore[method-assign]
    window.close()


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    shoot("light", "start.png", None)
    shoot("light", "editing.png", "Find x: isosceles triangle", "angle")
    shoot("dark", "dark.png", "Parallel lines: alternate angles")
    print(f"Saved pictures in {OUT}")
