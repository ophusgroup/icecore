"""Data locations outside the repository (override the root with ICECORE_DATA)."""
import os
from pathlib import Path

DATA_ROOT = Path(os.environ.get("ICECORE_DATA", "~/data/icecore")).expanduser()
FORWARD = DATA_ROOT / "forward"
RUNS = FORWARD / "runs"
LOGS = FORWARD / "logs"
TEMPLATES = DATA_ROOT / "scene" / "templates"
