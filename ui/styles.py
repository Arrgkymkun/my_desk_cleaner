"""UI style constants and CSS."""
from pathlib import Path

ICON_SIZE = 16
SPACING = 1

CONTENT_CSS = """
QWidget { background: rgba(0,0,0,0); }
QWidget#content { background: rgba(0,0,0,0.68); border-radius: 8px; }
"""

LIST_CSS = """
QListWidget { background: transparent; color: white; border: none; }
QListWidget::item { padding: 6px; }
"""

TITLE_CSS = """
QPushButton { color: white; background: transparent; border: none; }
QPushButton#closeButton:hover { background: rgba(255,0,0,0.2); }
"""

def icons_dir_for_project(project_root: Path) -> Path:
    return project_root / "icons"
