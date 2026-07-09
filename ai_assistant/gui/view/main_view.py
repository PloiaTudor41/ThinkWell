"""Main view for ThinkWell – UI layout.

The original ``MainView`` class has been replaced by a thin wrapper that
instantiates the new ``DashboardView`` component.  All existing UI logic
remains unchanged; the wrapper exists solely for backward compatibility with
imports that expect ``gui.view.main_view.MainView``.
"""

import customtkinter as ctk

# Import the new dashboard view.
from .dashboard_view import DashboardView


class MainView:
    """Thin wrapper that creates the dashboard layout.

    ``parent`` is the root ``CTk`` window created in ``gui/app.py``.
    """

    def __init__(self, parent: ctk.CTk):
        # The dashboard view handles its own internal layout and callbacks.
        self.dashboard = DashboardView(parent)
        self.dashboard.pack(fill="both", expand=True)
