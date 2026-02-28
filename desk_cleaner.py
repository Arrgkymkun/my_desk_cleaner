from __future__ import annotations

from pathlib import Path
import sys

from ui import run


def main() -> int:
    # project root is parent of this file
    project_root = Path(__file__).resolve().parent
    return run.start(project_root)


if __name__ == "__main__":
    raise SystemExit(main())
