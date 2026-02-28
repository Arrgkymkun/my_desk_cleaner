"""Sync helper: combine scanning Desktop shortcuts and extracting icons into one callable function
with progress callback support.

API:
    sync_shortcuts(project_root: Path, size:int=64, dry_run:bool=False, verbose:bool=False,
                   progress_callback: Optional[Callable[[str,int],None]]=None, force:bool=False)

progress_callback(step, percent) will be called from the worker thread; step is a short string and
percent is 0-100 integer.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Optional, Callable

# reuse existing logic
from scan_shortcuts_to_folder import get_desktop_paths, ensure_shortcuts_folder, move_shortcuts
from shortcuts_to_icons import ensure_icons_folder, process_shortcut


def _call_progress(cb: Optional[Callable[[str, int], None]], step: str, percent: int) -> None:
    try:
        if cb:
            cb(step, int(percent))
    except Exception:
        # progress callback must not crash sync
        pass


def sync_shortcuts(project_root: Path,
                   size: int = 64,
                   dry_run: bool = False,
                   verbose: bool = False,
                   progress_callback: Optional[Callable[[str, int], None]] = None,
                   force: bool = False) -> dict:
    """Scan desktop, move .lnk into project shortcuts, extract icons and write icons_map.

    Returns icons_map dict.
    """
    _call_progress(progress_callback, "scanning", 0)

    project_root = Path(project_root)
    dest = ensure_shortcuts_folder(project_root)

    desks = get_desktop_paths()
    if not desks:
        _call_progress(progress_callback, "no_desktop", 5)
        return {}

    # move shortcuts
    _call_progress(progress_callback, "moving", 5)
    moved = move_shortcuts(desks, dest, dry_run=dry_run, verbose=verbose)
    _call_progress(progress_callback, "moved", 10)

    # ensure icons folder
    icons_dir = ensure_icons_folder(project_root)

    # enumerate shortcuts to process
    lnk_files = list(dest.glob("*.lnk"))
    total = len(lnk_files)
    icons_map: dict[str, str] = {}

    # load previous icons_map to keep names stable and avoid regenerating duplicates
    prev_map: dict[str, str] = {}
    try:
        import json
        appdata = os.getenv('APPDATA')
        candidates = []
        if appdata:
            candidates.append(Path(appdata) / 'DeskCleaner' / 'ui' / 'icons_map.json')
        candidates.append(project_root / 'ui' / 'icons_map.json')
        for mp in candidates:
            if mp.exists():
                try:
                    with open(mp, 'r', encoding='utf-8') as f:
                        prev_map = json.load(f) or {}
                    break
                except Exception:
                    continue
    except Exception:
        prev_map = {}

    # reverse map: shortcut relative path -> icon name
    prev_by_rel = {v: k for k, v in prev_map.items()}

    if total == 0:
        _call_progress(progress_callback, "no_shortcuts", 90)
    for i, lnk in enumerate(lnk_files, start=1):
        base = lnk.stem
        rel = str((Path('shortcuts') / lnk.name).as_posix())

        # prefer previous stable name if this shortcut was already mapped
        prev_name = prev_by_rel.get(rel)
        unique = prev_name if prev_name else base
        j = 1
        # avoid duplicate names within this run only; do not consider existing files
        while unique in icons_map and icons_map.get(unique) != rel:
            unique = f"{base}_{j}"
            j += 1

        # progress percent: between 10 and 90
        percent = 10 + int((i - 1) / max(1, total) * 80)
        _call_progress(progress_callback, f"processing:{lnk.name}", percent)

        # If icon exists and not force, skip (process_shortcut also skips)
        out_path = icons_dir / f"{unique}.png"
        if out_path.exists() and not force:
            if verbose:
                print(f"Skipping existing icon: {out_path}")
            icons_map[unique] = rel
            continue

        ok = process_shortcut(lnk, icons_dir, size=size, dry_run=dry_run, verbose=verbose, out_name=unique)
        if ok:
            icons_map[unique] = rel

    _call_progress(progress_callback, "writing_map", 95)

    # write icons_map to APPDATA if available, else project ui/
    appdata = os.getenv('APPDATA')
    if appdata:
        appdata_dir = Path(appdata) / 'DeskCleaner' / 'ui'
    else:
        appdata_dir = project_root / 'ui'
    appdata_dir.mkdir(parents=True, exist_ok=True)
    map_path = appdata_dir / 'icons_map.json'

    if not dry_run:
        try:
            import json
            with open(map_path, 'w', encoding='utf-8') as f:
                json.dump(icons_map, f, indent=2, ensure_ascii=False)
            if verbose:
                print(f"Wrote icons map to {map_path}")
        except Exception as e:
            if verbose:
                print(f"Failed to write icons map: {e}")

    _call_progress(progress_callback, "done", 100)
    return icons_map
