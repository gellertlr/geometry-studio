"""Shared test setup."""

import os

# Run Qt without a display. This must be set before any QApplication is created.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
