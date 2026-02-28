"""Scan Windows Desktop for .lnk files and move them into the project's `shortcuts/` folder.

Usage:
    python scan_shortcuts_to_folder.py [--dry-run] [--verbose]

- Scans the current user's Desktop.
- `--dry-run` will only print actions without moving files.
"""
from __future__ import annotations

import argparse
import os
import shutil
from pathlib import Path
import sys


def get_desktop_paths() -> list[Path]:
	"""Return a list containing the current user's Desktop path if it exists.

	(Kept as a list for compatibility with the rest of the script.)
	"""
	paths: list[Path] = []
	user = os.environ.get("USERPROFILE")
	if user:
		p = Path(user) / "Desktop"
		if p.exists():
			paths.append(p)

	# Fallback: try HOMEPATH/HOMEDRIVE
	if not paths:
		home = os.environ.get("HOMEDRIVE") and os.environ.get("HOMEPATH")
		if home:
			p = Path(os.path.join(os.environ.get("HOMEDRIVE", ""), os.environ.get("HOMEPATH", ""))) / "Desktop"
			if p.exists():
				paths.append(p)

	return paths


def ensure_shortcuts_folder(project_root: Path) -> Path:
	dest = project_root / "shortcuts"
	dest.mkdir(parents=True, exist_ok=True)
	return dest


def unique_dest(dest_dir: Path, name: str) -> Path:
	target = dest_dir / name
	if not target.exists():
		return target

	stem = Path(name).stem
	suffix = Path(name).suffix
	i = 1
	while True:
		candidate = dest_dir / f"{stem} ({i}){suffix}"
		if not candidate.exists():
			return candidate
		i += 1


def move_shortcuts(from_paths: list[Path], dest_dir: Path, dry_run: bool = False, verbose: bool = False) -> int:
	moved = 0
	for desk in from_paths:
		if verbose:
			print(f"Scanning: {desk}")
		for p in desk.glob("*.lnk"):
			try:
				target = unique_dest(dest_dir, p.name)
				if dry_run:
					print(f"[DRY-RUN] Would move: {p} -> {target}")
				else:
					shutil.move(str(p), str(target))
					if verbose:
						print(f"Moved: {p} -> {target}")
				moved += 1
			except Exception as e:
				print(f"Error moving {p}: {e}", file=sys.stderr)
	return moved


def parse_args() -> argparse.Namespace:
	parser = argparse.ArgumentParser(description="Scan Desktop for .lnk files and move them to project's shortcuts folder")
	parser.add_argument("--dry-run", action="store_true", help="Don't actually move files, only print planned actions")
	parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")
	return parser.parse_args()


def main() -> int:
	args = parse_args()
	project_root = Path(__file__).resolve().parent
	dest = ensure_shortcuts_folder(project_root)

	desks = get_desktop_paths()
	if not desks:
		print("No Desktop path found on this system.")
		return 1

	if args.verbose:
		print(f"Destination shortcuts folder: {dest}")

	moved = move_shortcuts(desks, dest, dry_run=args.dry_run, verbose=args.verbose)

	if args.dry_run:
		print(f"Dry run complete. {moved} shortcuts would be moved.")
	else:
		print(f"Done. {moved} shortcuts moved to {dest}.")

	return 0


if __name__ == "__main__":
	raise SystemExit(main())
