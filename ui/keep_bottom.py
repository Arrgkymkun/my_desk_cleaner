from __future__ import annotations

import ctypes


def send_to_bottom(hwnd: int) -> None:
    """Use Win32 SetWindowPos to move window to bottom of z-order."""
    try:
        user32 = ctypes.windll.user32
        HWND_BOTTOM = 1
        SWP_NOMOVE = 0x0002
        SWP_NOSIZE = 0x0001
        SWP_NOACTIVATE = 0x0010
        flags = SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE
        user32.SetWindowPos(hwnd, HWND_BOTTOM, 0, 0, 0, 0, flags)
    except Exception:
        pass
