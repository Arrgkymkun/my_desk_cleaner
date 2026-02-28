from __future__ import annotations

import sys
from pathlib import Path
import os
from typing import Optional

from PySide6.QtWidgets import QApplication

from .mainWindow import FloatingWindow


def start(project_root: Optional[Path] = None) -> int:
    """Start the UI. Returns the app exec return code.

    Example:
        from ui import run
        run.start()
    """
    if project_root is None:
        # Use a stable, writable location when running as a frozen .exe
        if getattr(sys, 'frozen', False):
            appdata = os.getenv('APPDATA')
            base = Path(appdata) / 'DeskCleaner' if appdata else Path.home() / 'DeskCleaner'
            base.mkdir(parents=True, exist_ok=True)
            project_root = base
        else:
            project_root = Path(__file__).resolve().parent.parent

    app = QApplication.instance() or QApplication(sys.argv)
    w = FloatingWindow(project_root)
    w.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(start())
