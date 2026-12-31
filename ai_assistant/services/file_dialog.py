"""file_dialog – unified file open/save dialogs.

On macOS the implementation uses ``NSOpenPanel`` and ``NSSavePanel`` via
``pyobjc`` for a native look.  On other platforms it falls back to the
standard ``tkinter.filedialog`` helpers.
"""

import sys
import pathlib

if sys.platform == "darwin":
    try:
        from AppKit import NSOpenPanel, NSSavePanel, NSApplication, NSApp
        from Foundation import NSURL
    except Exception:
        NSOpenPanel = None
        NSSavePanel = None
else:
    NSOpenPanel = None
    NSSavePanel = None

from tkinter import filedialog


def open_file(title: str = "Open File", filetypes: list = None) -> pathlib.Path | None:
    """Show a native open‑file dialog.

    Parameters
    ----------
    title : str
        Dialog window title.
    filetypes : list of (label, pattern) tuples
        Same format as ``tkinter.filedialog``.
    """
    if sys.platform == "darwin" and NSOpenPanel:
        panel = NSOpenPanel.openPanel()
        panel.setTitle_(title)
        panel.setAllowsMultipleSelection_(False)
        panel.setCanChooseDirectories_(False)
        panel.setCanChooseFiles_(True)
        if filetypes:
            # Convert tkinter patterns to UTIs – use generic "public.item" as fallback.
            panel.setAllowedFileTypes_(["public.item"])
        result = panel.runModal()
        if result == 1:  # NSFileHandlingPanelOKButton
            url = panel.URLs()[0]
            return pathlib.Path(url.path())
        return None
    else:
        filename = filedialog.askopenfilename(title=title, filetypes=filetypes)
        if not filename:
            return None
        return pathlib.Path(filename)


def save_file(title: str = "Save File", defaultextension: str = ".txt", filetypes: list = None) -> pathlib.Path | None:
    """Show a native save‑file dialog.

    Returns ``Path`` to the selected location or ``None``.
    """
    if sys.platform == "darwin" and NSSavePanel:
        panel = NSSavePanel.savePanel()
        panel.setTitle_(title)
        panel.setAllowedFileTypes_(["public.item"])
        panel.setExtensionHidden_(False)
        panel.setCanCreateDirectories_(True)
        panel.setNameFieldStringValue_("untitled" + defaultextension)
        result = panel.runModal()
        if result == 1:  # NSFileHandlingPanelOKButton
            url = panel.URL()
            return pathlib.Path(url.path())
        return None
    else:
        filename = filedialog.asksaveasfilename(
            title=title, defaultextension=defaultextension, filetypes=filetypes
        )
        if not filename:
            return None
        return pathlib.Path(filename)
