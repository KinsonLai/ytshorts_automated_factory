"""GUI package stub -- the CustomTkinter desktop interface.

This is an optional dependency (install with ``pip install avc[gui]``).
The full GUI implementation lives in this module but is only imported when
customtkinter is available.
"""

from avc.logging import get_logger

log = get_logger(__name__)


def run_gui() -> None:
    """Launch the desktop GUI.

    Raises ImportError if customtkinter is not installed.
    """
    import importlib

    if importlib.util.find_spec("customtkinter") is None:
        raise ImportError(
            "The GUI requires customtkinter. "
            "Install it with: pip install avc[gui]"
        )

    from avc.gui.app import App
    App().mainloop()
