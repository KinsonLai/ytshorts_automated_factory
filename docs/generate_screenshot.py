"""Render an automated screenshot of the AVC desktop GUI.

Run with:  python docs/generate_screenshot.py

This seeds demo data, opens the real CustomTkinter window, lets Tk paint a
frame, captures the exact outer window rectangle with Pillow, then closes it.
The result is written to ``docs/app_screenshot.png`` for the README.
"""

from __future__ import annotations

import contextlib
import ctypes
import os
import sys
import time
from ctypes.wintypes import RECT
from pathlib import Path

# Use a throwaway database for the demo so we never touch the real avc.db and
# the seeded rows are deterministic on every run.
_demo_db = Path(__file__).resolve().parent / "demo.db"
os.environ["AVC_DATABASE_URL"] = f"sqlite:///{_demo_db}"
_demo_db.unlink(missing_ok=True)

# Align logical and physical pixels so window-rect coordinates match the
# screen-grab coordinate space (avoids offset/scaling on HiDPI displays).
with contextlib.suppress(Exception):  # pragma: no cover - non-Windows or already set
    ctypes.windll.shcore.SetProcessDpiAwareness(2)  # PROCESS_PER_MONITOR_DPI_AWARE

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from PIL import ImageGrab  # noqa: E402

from avc.gui.app import App, seed_demo_data  # noqa: E402

user32 = ctypes.windll.user32


def _window_rect(hwnd: int) -> RECT:
    rect = RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(rect))
    return rect


def main() -> None:
    seed_demo_data()
    app = App()
    app.update_idletasks()
    app.update()
    time.sleep(0.6)
    app.update()

    rect = _window_rect(app.winfo_id())
    bbox = (rect.left, rect.top, rect.right, rect.bottom)
    shot = ImageGrab.grab(bbox)

    out = ROOT / "docs" / "app_screenshot.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    shot.save(out)
    print(f"Wrote {out} ({shot.width}x{shot.height})")
    app.destroy()


if __name__ == "__main__":
    main()
