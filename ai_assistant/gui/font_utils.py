"""font_utils – helper to obtain the appropriate system font.

On macOS the native San Francisco UI font ("SF Pro Display") is used via
``AppKit.NSFont``. On Windows we fall back to "Segoe UI" and on any other
platform we use "Arial".

The function returns a tuple ``(font_name, size)`` that can be passed to
``customtkinter.set_default_font``.
"""

import sys

if sys.platform == "darwin":
    try:
        from AppKit import NSFont
    except Exception:
        NSFont = None
else:
    NSFont = None


def get_system_font(size: int = 12) -> tuple:
    """Return a ``(font_name, size)`` pair appropriate for the current OS.

    Parameters
    ----------
    size : int, optional
        Desired point size (default 12).
    """
    if sys.platform == "darwin" and NSFont:
        # Use the San Francisco family. ``SF Pro Text`` is the standard UI font.
        # ``NSFont`` returns an ``NSFont`` object; its ``fontName()`` yields the string.
        font = NSFont.fontWithName_size_("SF Pro Display", size)
        if font:
            return (font.fontName(), size)
        # Fallback to system font if specific name not found.
        sys_font = NSFont.systemFontOfSize_(size)
        return (sys_font.fontName(), size)
    elif sys.platform == "win32":
        return  ("Segoe UI", size)
    else:
        return ("Arial", size)
