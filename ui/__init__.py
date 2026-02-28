"""UI package for Desk Cleaner.

Expose `run` so external callers can start the UI:

    from ui import run
    run.start()
"""
from . import run

__all__ = ["run"]
