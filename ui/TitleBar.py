from __future__ import annotations

from __future__ import annotations

from pathlib import Path
import sys
import threading
import sync

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QWidget, QHBoxLayout, QLabel, QPushButton, QSizePolicy

from .styles import TITLE_CSS


class TitleBar(QWidget):
    syncFinished = Signal()
    syncProgress = Signal(str, int)
    def __init__(self, parent=None):
        super().__init__(parent)
        # make a taller draggable area if parent/layout allows
        self.setFixedHeight(20)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(6, 0, 6, 0)
        layout.setSpacing(6)

        spacer = QLabel("")
        spacer.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        layout.addWidget(spacer)

        # sync button to scan shortcuts and extract icons
        self.sync_btn = QPushButton("⟳")
        self.sync_btn.setFixedSize(20, 20)
        self.sync_btn.setObjectName("syncButton")
        self.sync_btn.setToolTip("Scan desktop and extract icons")
        self.sync_btn.clicked.connect(self._on_sync_clicked)
        layout.addWidget(self.sync_btn)

        self.close_btn = QPushButton("✕")
        self.close_btn.setFixedSize(20, 20)
        self.close_btn.setObjectName("closeButton")
        layout.addWidget(self.close_btn)

        self.setStyleSheet(TITLE_CSS)

    def _on_sync_clicked(self) -> None:
        # Run the two scripts in a background thread so UI stays responsive
        def runner(btn: QPushButton):
            try:
                btn.setEnabled(False)
                btn.setText("…")

                win = self.window()
                project_root: Path = getattr(win, "project_root", Path(__file__).resolve().parents[1])
                # call sync.sync_shortcuts directly with a progress callback
                def progress_cb(step: str, percent: int):
                    try:
                        # emit a signal to main thread
                        self.syncProgress.emit(step, int(percent))
                    except Exception:
                        pass

                try:
                    sync.sync_shortcuts(project_root, size=64, dry_run=False, verbose=True, progress_callback=progress_cb, force=False)
                except Exception as e:
                    print(f"Sync failed: {e}")
            finally:
                btn.setEnabled(True)
                btn.setText("⟳")
                try:
                    # notify UI that sync finished (signal is thread-safe)
                    self.syncFinished.emit()
                except Exception:
                    pass

        t = threading.Thread(target=runner, args=(self.sync_btn,), daemon=True)
        t.start()

    def mousePressEvent(self, event):
        # TitleBar itself tracks press/move for drag handled in main window
        if event.button() == Qt.LeftButton:
            self._start_pos = event.globalPosition().toPoint()
            self._window_pos = self.window().pos()

    def mouseMoveEvent(self, event):
        if getattr(self, "_start_pos", None) is not None:
            current = event.globalPosition().toPoint()
            delta = current - self._start_pos
            self.window().move(self._window_pos + delta)

    def mouseReleaseEvent(self, event):
        self._start_pos = None
