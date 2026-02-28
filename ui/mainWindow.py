from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

from PySide6.QtCore import Qt, QSize, QTimer, QCoreApplication
from PySide6.QtWidgets import QWidget, QListWidget, QListWidgetItem, QVBoxLayout
from PySide6.QtGui import QIcon

from .TitleBar import TitleBar
from .styles import ICON_SIZE, SPACING, CONTENT_CSS, LIST_CSS
from .icon_loader import list_icons
from .open_app import launch_by_name
from .keep_bottom import send_to_bottom


class FloatingWindow(QWidget):
    def __init__(self, project_root: Path, parent=None):
        super().__init__(parent)
        self.project_root = project_root
        self.icons_path = project_root / "icons"

        # Top-level window so it shows in taskbar, but frameless visually
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Window)
        try:
            self.setWindowTitle("Desk Cleaner")
        except Exception:
            pass
        self.setAttribute(Qt.WA_TranslucentBackground)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)

        # Content widget holds a top margin and titlebar + list
        content = QWidget(self)
        content.setObjectName("content")
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(8, 12, 8, 8)  # extra top margin
        content_layout.setSpacing(0)

        # Title bar
        self.title = TitleBar(self)
        self.title.close_btn.clicked.connect(QCoreApplication.quit)
        # reload icons when sync finishes
        try:
            self.title.syncFinished.connect(self._on_sync_finished)
            # connect progress signal to show simple console output
            try:
                self.title.syncProgress.connect(lambda step, pct: print(f"Sync progress: {step} {pct}%"))
            except Exception:
                pass
        except Exception:
            pass
        content_layout.addWidget(self.title)

        # List
        self.list_widget = QListWidget()
        self.list_widget.setSpacing(SPACING)
        from PySide6.QtWidgets import QAbstractItemView

        self.list_widget.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.list_widget.setStyleSheet(LIST_CSS)
        self.list_widget.setIconSize(QSize(ICON_SIZE, ICON_SIZE))
        content_layout.addWidget(self.list_widget)

        # apply content CSS so the semi-transparent black background is visible
        try:
            content.setStyleSheet(CONTENT_CSS)
        except Exception:
            pass

        main_layout.addWidget(content)

        self.resize(340, 420)
        self._load_items()

        self.list_widget.itemActivated.connect(self._on_item_activated)

        # place near top-right
        screen = self.screen().availableGeometry()
        x = screen.x() + screen.width() - self.width() - 24
        y = screen.y() + 24
        self.move(x, y)

    def showEvent(self, event):
        super().showEvent(event)
        try:
            hwnd = int(self.winId())
            send_to_bottom(hwnd)
            timer = QTimer(self)
            timer.timeout.connect(lambda: send_to_bottom(hwnd))
            timer.start(1000)
            self._bottom_timer = timer
        except Exception:
            pass

    def _load_items(self):
        # clear previous items then load current PNGs
        self.list_widget.clear()
        png_files = list_icons(self.icons_path)
        for p in png_files:
            name = p.stem
            item = QListWidgetItem()
            item.setIcon(QIcon(str(p)))
            item.setText(name)
            item.setTextAlignment(Qt.AlignVCenter)
            self.list_widget.addItem(item)

    def _on_sync_finished(self) -> None:
        # Called when TitleBar's background sync completes; reload icons
        try:
            self._load_items()
        except Exception as e:
            print(f"Error reloading icons after sync: {e}")

    def _on_item_activated(self, item: QListWidgetItem) -> None:
        name = item.text()
        launched = launch_by_name(self.project_root, name)
        if not launched:
            print(f"No shortcut found for '{name}'")

    # allow dragging by clicking title/content area (handled in TitleBar and here for other areas)
    def mousePressEvent(self, event):
        if event.button() != Qt.LeftButton:
            return super().mousePressEvent(event)
        local_pos = event.position().toPoint()
        widget = self.childAt(local_pos)

        w = widget
        while w is not None:
            if w is self.list_widget or w is self.list_widget.viewport():
                return super().mousePressEvent(event)
            w = w.parentWidget()

        self._drag_active = True
        self._drag_start = event.globalPosition().toPoint()
        self._window_start = self.pos()

    def mouseMoveEvent(self, event):
        if getattr(self, "_drag_active", False) and getattr(self, "_drag_start", None) is not None:
            current = event.globalPosition().toPoint()
            delta = current - self._drag_start
            self.move(self._window_start + delta)
        else:
            super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._drag_active = False
            self._drag_start = None
            self._window_start = None
        super().mouseReleaseEvent(event)
