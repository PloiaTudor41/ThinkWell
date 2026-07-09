"""mac_menu – optional macOS native menu bar implementation.

The module provides a single helper ``install_menu(root)`` that, on macOS,
creates a ``tkinter.Menu`` attached to the given ``CustomTkinter`` root window.
On other platforms the function is a no‑op and returns ``None``.

All callbacks are thin wrappers that invoke the existing UI components
(SideBar, ChatPanel, etc.) so no new business logic is introduced.
"""

import sys

# Import tkinter lazily – it is always available as part of the Python stdlib.
if sys.platform == "darwin":
    import tkinter as tk
    from tkinter import messagebox

    def _new_chat(main_win):
        """Clear the current conversation (same as the Sidebar "Clear Conversation" button)."""
        try:
            main_win.sidebar._clear_conversation()
        except Exception as e:
            print(f"Failed to clear chat via menu: {e}")

    def _open_file(main_win):
        """Open a file via the Sidebar's attach‑file helper (clipboard/paste)."""
        try:
            main_win.sidebar._attach_file()
        except Exception as e:
            print(f"Failed to open file via menu: {e}")

    def _save_conversation(main_win):
        """Export the conversation to a markdown file (Sidebar's export button)."""
        try:
            main_win.sidebar._export_conversation()
        except Exception as e:
            print(f"Failed to export conversation via menu: {e}")

    def _toggle_dark_mode(main_win):
        """Toggle the appearance mode (mirrors the Sidebar dark‑mode switch)."""
        try:
            # The Sidebar already knows how to toggle; reuse its method.
            main_win.sidebar._toggle_theme()
        except Exception as e:
            print(f"Failed to toggle theme via menu: {e}")

    def _about(root):
        """Show a simple About dialog."""
        messagebox.showinfo("About ThinkWell", "ThinkWell AI Assistant\nVersion 1.0.0\n© 2026 Ploia Tudor")

    def install_menu(root):
        """Create and attach a native macOS menubar.

        Parameters
        ----------
        root: ctk.CTk
            The CustomTkinter root window created in ``gui/app.py``.
        Returns
        -------
        tk.Menu or None
            The created menu object on macOS, otherwise ``None``.
        """
        # Guard against being called on non‑mac platforms (should never happen).
        if sys.platform != "darwin":
            return None

        # The underlying Tk interpreter is accessible via ``root.tk``.
        menubar = tk.Menu(root)

        # File menu ------------------------------------------------------
        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="New Chat", accelerator="⌘N", command=lambda: _new_chat(root.main_win))
        file_menu.add_command(label="Open…", accelerator="⌘O", command=lambda: _open_file(root.main_win))
        file_menu.add_command(label="Save Conversation…", accelerator="⌘S", command=lambda: _save_conversation(root.main_win))
        file_menu.add_separator()
        file_menu.add_command(label="Quit", accelerator="⌘Q", command=root.quit)
        menubar.add_cascade(label="File", menu=file_menu)

        # Edit menu ------------------------------------------------------
        edit_menu = tk.Menu(menubar, tearoff=0)
        edit_menu.add_command(label="Copy", accelerator="⌘C", command=lambda: root.focus_get().event_generate('<<Copy>>'))
        edit_menu.add_command(label="Paste", accelerator="⌘V", command=lambda: root.focus_get().event_generate('<<Paste>>'))
        menubar.add_cascade(label="Edit", menu=edit_menu)

        # View menu ------------------------------------------------------
        view_menu = tk.Menu(menubar, tearoff=0)
        view_menu.add_command(label="Toggle Dark Mode", accelerator="⌘D", command=lambda: _toggle_dark_mode(root.main_win))
        menubar.add_cascade(label="View", menu=view_menu)

        # Help menu ------------------------------------------------------
        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="About", command=lambda: _about(root))
        menubar.add_cascade(label="Help", menu=help_menu)

        # Attach the menubar to the root window.
        root.tk.call("tk", "mac", "menuBar", "configure", "-menu", menubar)
        # For older Tcl/Tk versions the above call may not exist; fall back to classic config.
        try:
            root.config(menu=menubar)
        except Exception:
            pass
        return menubar
else:
    # Non‑mac platform – the function is a stub.
    def install_menu(root):
        return None
