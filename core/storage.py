"""JSON persistence.

One place that touches the filesystem. Two functions: save() and load().
The domain classes live in models.py; this module is unaware of them.
"""

from __future__ import annotations
from pathlib import Path
import json


def save(path: str | Path, payload: dict) -> None:
    """Write payload as pretty-printed JSON. Creates parent dirs if needed."""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def load(path: str | Path) -> dict:
    """Read a JSON file. Returns {} if the file does not exist.

    Raises json.JSONDecodeError if the file exists but is malformed.
    """
    p = Path(path)
    if not p.exists():
        return {}
    return json.loads(p.read_text(encoding="utf-8"))
