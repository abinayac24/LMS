"""Helpers for HTML-101 (shared builders live in datasets/tools/web_h.py)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools"))
from web_h import *  # noqa: F401,F403,E402
