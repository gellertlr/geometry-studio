"""The user's own style presets, kept in one JSON file."""

import json
from pathlib import Path

from geostudio.render.style import Style, style_from_dict, style_to_dict


def load_presets(path: Path) -> dict[str, Style]:
    """Saved presets by name. A missing or damaged file gives none."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return {str(name): style_from_dict(values) for name, values in data.items()}
    except (OSError, ValueError, TypeError, AttributeError):
        return {}


def save_presets(path: Path, presets: dict[str, Style]) -> None:
    """Write all presets."""
    path.parent.mkdir(parents=True, exist_ok=True)
    data = {name: style_to_dict(style) for name, style in presets.items()}
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")
