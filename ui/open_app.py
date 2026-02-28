from __future__ import annotations

import os
from pathlib import Path
from typing import Optional
import json

# cache mapping to avoid reloading repeatedly
_icons_map_cache: dict | None = None


def _load_icons_map(project_root: Path) -> dict:
    global _icons_map_cache
    if _icons_map_cache is not None:
        return _icons_map_cache
    # First try user AppData location for portability (Windows APPDATA)
    import os
    appdata = os.getenv('APPDATA')
    candidates = []
    if appdata:
        candidates.append(Path(appdata) / 'DeskCleaner' / 'ui' / 'icons_map.json')
    # fallback to project-local ui/icons_map.json
    candidates.append(project_root / 'ui' / 'icons_map.json')

    for map_path in candidates:
        if map_path.exists():
            try:
                with open(map_path, 'r', encoding='utf-8') as f:
                    _icons_map_cache = json.load(f)
                    return _icons_map_cache
            except Exception:
                # try next candidate
                _icons_map_cache = {}
                continue

    _icons_map_cache = {}
    return _icons_map_cache


def find_shortcut_path(project_root: Path, name: str) -> Optional[Path]:
    """Find exact or best-matching .lnk for the given name in project shortcuts folder."""
    shortcuts_dir = project_root / "shortcuts"
    exact = shortcuts_dir / f"{name}.lnk"
    if exact.exists():
        return exact
    if not shortcuts_dir.exists():
        return None
    candidates = list(shortcuts_dir.glob(f"{name}*.lnk"))
    return candidates[0] if candidates else None


def launch_by_name(project_root: Path, name: str) -> bool:
    """Launch a shortcut found by name. Returns True on success."""
    # try mapping file first
    icons_map = _load_icons_map(project_root)
    mapped = icons_map.get(name)
    if mapped:
        p = project_root / Path(mapped)
        if p.exists():
            try:
                os.startfile(str(p))
                return True
            except Exception:
                pass

    # fallback: try to find by name in shortcuts folder
    p = find_shortcut_path(project_root, name)
    if not p:
        return False
    try:
        os.startfile(str(p))
        return True
    except Exception:
        return False
