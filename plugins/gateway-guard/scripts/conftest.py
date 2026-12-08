"""Pytest entry for the shared fixtures of the hook tests."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from hook_testkit import make_root, state  # noqa: F401
