from __future__ import annotations

from pathlib import Path
from typing import List


def list_icons(icons_dir: Path) -> List[Path]:
    """Return sorted list of PNG icon Paths in `icons_dir`."""
    if not icons_dir.exists():
        return []
    return sorted([p for p in icons_dir.glob("*.png")])
