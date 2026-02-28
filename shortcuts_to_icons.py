"""Extract icons from .lnk files in `shortcuts/` and save them into `icons/` as PNG.

Usage:
    python shortcuts_to_icons.py [--size SIZE] [--dry-run] [--verbose]

Requirements:
    - pywin32
    - pillow

Behavior:
    - For each `.lnk` file in the project's `shortcuts/`, the script reads the
      `IconLocation` (if present) or the `TargetPath`, extracts an icon (from
      .ico or resource inside .exe/.dll) and writes a PNG into `icons/`.
    - Filenames are derived from the shortcut filename (e.g. `MyApp.lnk` -> `MyApp.png`).
"""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import json
import shutil
import sys
from typing import Optional, Tuple

from PIL import Image

try:
    import win32com.client
    import win32con
    import win32gui
    import win32ui
    import win32api
except Exception as e:  # pragma: no cover - environment dependent
    print("Error importing pywin32 modules. Ensure pywin32 is installed.", file=sys.stderr)
    raise


def ensure_icons_folder(project_root: Path) -> Path:
    dest = project_root / "icons"
    dest.mkdir(parents=True, exist_ok=True)
    return dest


def parse_icon_location(icon_location: str) -> Tuple[str, int]:
    """Parse an IconLocation like 'C:\\path\\file.dll,3' -> (path, index)

    If there is no index, returns 0.
    """
    if not icon_location:
        return "", 0

    # Some IconLocation strings are like 'path, index' or 'path,index'
    parts = icon_location.rsplit(',', 1)
    if len(parts) == 2 and parts[1].strip().lstrip('-').isdigit():
        return parts[0].strip('" '), int(parts[1].strip())
    return icon_location.strip('" '), 0


def lnk_info(lnk_path: Path) -> Tuple[Optional[str], Optional[str]]:
    """Return (icon_location, target_path) for a .lnk file using WScript.Shell.

    Either field may be empty/None.
    """
    shell = win32com.client.Dispatch("WScript.Shell")
    shortcut = shell.CreateShortcut(str(lnk_path))
    icon_loc = getattr(shortcut, "IconLocation", None)
    target = getattr(shortcut, "TargetPath", None)
    return icon_loc, target


def extract_icon_from_file(file_path: str, index: int = 0) -> Optional[int]:
    """Extract an HICON from a file (exe/dll) at given index.

    Returns an HICON handle or None.
    """
    try:
        # ExtractIconEx returns (large_icons, small_icons)
        large, small = win32gui.ExtractIconEx(file_path, index)
        hicon = None
        if large:
            hicon = large[0]
            # destroy any leftover small icons
            for h in small:
                win32gui.DestroyIcon(h)
        elif small:
            hicon = small[0]
        return hicon
    except Exception:
        return None


def hicon_to_pil(hicon, size: int = 64) -> Optional[Image.Image]:
    """Convert a HICON handle to a PIL.Image (RGBA).

    Caller is responsible for destroying the icon via win32gui.DestroyIcon(hicon)
    after conversion.
    """
    try:
        # Determine desired size
        width = height = size

        hdc = win32gui.GetDC(0)
        hdc_obj = win32ui.CreateDCFromHandle(hdc)
        hbmp = win32ui.CreateBitmap()
        hbmp.CreateCompatibleBitmap(hdc_obj, width, height)
        hdc_mem = hdc_obj.CreateCompatibleDC()
        hdc_mem.SelectObject(hbmp)

        # Draw the icon into the memory DC
        win32gui.DrawIconEx(hdc_mem.GetSafeHdc(), 0, 0, hicon, width, height, 0, 0, win32con.DI_NORMAL)

        bmpinfo = hbmp.GetInfo()
        bmpstr = hbmp.GetBitmapBits(True)

        img = Image.frombuffer('RGBA', (bmpinfo['bmWidth'], bmpinfo['bmHeight']), bmpstr, 'raw', 'BGRA')

        # Cleanup
        hdc_mem.DeleteDC()
        win32gui.ReleaseDC(0, hdc)
        win32gui.DestroyIcon(hicon)
        win32gui.DeleteObject(hbmp.GetHandle())

        # Ensure correct orientation and return
        return img
    except Exception:
        try:
            win32gui.DestroyIcon(hicon)
        except Exception:
            pass
        return None


def save_icon_image(img: Image.Image, dest_path: Path, size: int = 64) -> None:
    # Resize to requested size while preserving alpha
    img = img.convert("RGBA")
    if img.size != (size, size):
        img = img.resize((size, size), Image.LANCZOS)
    img.save(dest_path, format="PNG")


def process_shortcut(lnk_path: Path, icons_dir: Path, size: int = 64, dry_run: bool = False, verbose: bool = False, out_name: Optional[str] = None) -> bool:
    try:
        icon_loc, target = lnk_info(lnk_path)
        if verbose:
            print(f"Processing: {lnk_path.name} | IconLocation={icon_loc} | Target={target}")

        name = out_name if out_name else lnk_path.stem
        out_path = icons_dir / f"{name}.png"

        # If the output PNG already exists, skip work (avoid re-generating)
        if out_path.exists():
            if verbose:
                print(f"Icon already exists, skipping: {out_path}")
            return True

        # If IconLocation points to a .ico file, use it directly
        if icon_loc:
            icon_file, idx = parse_icon_location(icon_loc)
            if icon_file and icon_file.lower().endswith('.ico') and Path(icon_file).exists():
                if dry_run:
                    print(f"[DRY-RUN] Would copy .ico -> {out_path}")
                    return True
                with Image.open(icon_file) as im:
                    save_icon_image(im, out_path, size=size)
                    if verbose:
                        print(f"Saved icon from .ico: {out_path}")
                    return True

            # Otherwise try to extract from the file (exe/dll)
            if icon_file and Path(icon_file).exists():
                hicon = extract_icon_from_file(icon_file, idx)
                if hicon:
                    img = hicon_to_pil(hicon, size=size)
                    if img is not None:
                        if dry_run:
                            print(f"[DRY-RUN] Would write extracted icon -> {out_path}")
                            return True
                        save_icon_image(img, out_path, size=size)
                        if verbose:
                            print(f"Saved extracted icon: {out_path}")
                        return True

        # Fallback: try target path
        if target and Path(target).exists():
            t = Path(target)
            if t.suffix.lower() == '.ico':
                if dry_run:
                    print(f"[DRY-RUN] Would copy .ico -> {out_path}")
                    return True
                with Image.open(str(t)) as im:
                    save_icon_image(im, out_path, size=size)
                    if verbose:
                        print(f"Saved icon from target .ico: {out_path}")
                    return True

            # Try to extract from target executable/dll
            hicon = extract_icon_from_file(str(t), 0)
            if hicon:
                img = hicon_to_pil(hicon, size=size)
                if img is not None:
                    if dry_run:
                        print(f"[DRY-RUN] Would write extracted icon -> {out_path}")
                        return True
                    save_icon_image(img, out_path, size=size)
                    if verbose:
                        print(f"Saved extracted icon from target: {out_path}")
                    return True

        if verbose:
            print(f"No icon found for {lnk_path.name}")
        return False
    except Exception as e:
        print(f"Error processing {lnk_path}: {e}", file=sys.stderr)
        return False


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Extract icons from .lnk files in shortcuts/ and save to icons/")
    parser.add_argument("--size", type=int, default=64, help="Icon pixel size (square). Default: 64")
    parser.add_argument("--dry-run", action="store_true", help="Don't write files, only show planned actions")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    project_root = Path(__file__).resolve().parent

    shortcuts_dir = project_root / "shortcuts"
    if not shortcuts_dir.exists():
        print(f"Shortcuts folder not found: {shortcuts_dir}")
        return 1

    icons_dir = ensure_icons_folder(project_root)

    lnk_files = list(shortcuts_dir.glob("*.lnk"))
    if not lnk_files:
        print("No .lnk files found in shortcuts/.")
        return 0

    succeeded = 0
    icons_map: dict[str, str] = {}
    for lnk in lnk_files:
        base = lnk.stem
        unique = base
        i = 1
        # ensure unique icon filename (avoid collisions)
        while unique in icons_map or (icons_dir / f"{unique}.png").exists():
            unique = f"{base}_{i}"
            i += 1

        # store relative path from project root (use forward slashes)
        rel = str((Path('shortcuts') / lnk.name).as_posix())
        icons_map[unique] = rel

        ok = process_shortcut(lnk, icons_dir, size=args.size, dry_run=args.dry_run, verbose=args.verbose, out_name=unique)
        if ok:
            succeeded += 1

    print(f"Done. Extracted icons for {succeeded}/{len(lnk_files)} shortcuts into {icons_dir}.")

    # write icons map for UI to safely map icon -> shortcut
    # Prefer writing the icons_map to the user's AppData folder for portability
    # e.g., %APPDATA%\DeskCleaner\ui\icons_map.json on Windows
    appdata = os.getenv('APPDATA')
    if appdata:
        appdata_dir = Path(appdata) / 'DeskCleaner' / 'ui'
    else:
        # fallback to project-local ui/ if APPDATA not available
        appdata_dir = project_root / 'ui'

    appdata_dir.mkdir(parents=True, exist_ok=True)
    map_path = appdata_dir / 'icons_map.json'

    if args.dry_run:
        print(f"[DRY-RUN] Would write icons map to {map_path} with {len(icons_map)} entries")
    else:
        try:
            with open(map_path, 'w', encoding='utf-8') as f:
                json.dump(icons_map, f, indent=2, ensure_ascii=False)
            if args.verbose:
                print(f"Wrote icons map to {map_path}")
        except Exception as e:
            print(f"Failed to write icons map: {e}", file=sys.stderr)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
