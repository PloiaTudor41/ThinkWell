"""MainWindow layout for the ThinkWell AI Assistant.

The design mirrors a modern macOS application:
- A left sidebar for settings and navigation with a slightly narrower width.
- A central chat panel that displays messages in rounded bubbles.
- Generous padding and a subtle drop shadow effect provided by CustomTkinter.

All UI components are built with CustomTkinter widgets that respect the
Apple-inspired theme defined in `gui/themes.py`.
"""

import customtkinter as ctk

# Import sub‑components.
from .sidebar import SideBar
from .chat_panel import ChatPanel


from .view.main_view import MainView

# Backward compatibility: expose the original name.

class MainWindow(MainView):
    """Deprecated alias for ``MainView``. Maintained for existing imports.
    New code should import ``MainView`` from ``gui.view``.
    """
    """Container that assembles the sidebar and chat panel.

    `parent` is the root `CTk` window created in `app.py`.
    """

    def __init__(self, parent: ctk.CTk):
        # Initialise via MainView which now builds the DashboardView.
        super().__init__(parent)
