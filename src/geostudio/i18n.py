"""Language support: English, and Afrikaans for the interface and for notes on diagrams.

Text in the program is written in English. `tr` looks it up in the chosen language's
catalogue and returns it unchanged if there is no translation, so a missing entry shows
English instead of failing. This module has no Qt in it, so the model can use it too.
"""

import re
from functools import cache
from types import ModuleType

from geostudio.translations import af

LANGUAGES = {"en": "English", "af": "Afrikaans"}
DEFAULT_LANGUAGE = "en"

_language = DEFAULT_LANGUAGE


def language() -> str:
    """The code of the language in use."""
    return _language


def set_language(code: str) -> None:
    """Choose the language. Unknown codes fall back to English."""
    global _language
    _language = code if code in LANGUAGES else DEFAULT_LANGUAGE


# Imported by name, not looked up at run time, so that the packaged app includes them.
CATALOGUES: dict[str, ModuleType] = {"af": af}


def _catalogue(code: str) -> ModuleType | None:
    return CATALOGUES.get(code)


@cache
def _compiled(code: str) -> list[tuple[re.Pattern[str], str]]:
    module = _catalogue(code)
    if module is None:
        return []
    return [(re.compile(f"^{pattern}$"), template) for pattern, template in module.PATTERNS]


def tr(text: str, language_code: str | None = None) -> str:
    """`text` in the chosen language, or as it is when there is no translation.

    Texts that vary, such as "Triangle ABC", are matched by the catalogue's patterns.
    A simple <b>...</b> wrapper is looked through, and leading and trailing spaces are kept.
    """
    code = language_code or _language
    module = _catalogue(code)
    if module is None or not text.strip():
        return text
    lead = text[: len(text) - len(text.lstrip())]
    trail = text[len(text.rstrip()) :]
    core = text.strip()
    found = module.EXACT.get(core)
    if found is None:
        for pattern, template in _compiled(code):
            match = pattern.match(core)
            if match:
                found = template.format(*match.groups())
                break
    if found is None and core.startswith("<b>") and core.endswith("</b>"):
        inner = tr(core[3:-4], code)
        found = f"<b>{inner}</b>" if inner != core[3:-4] else None
    return text if found is None else f"{lead}{found}{trail}"
