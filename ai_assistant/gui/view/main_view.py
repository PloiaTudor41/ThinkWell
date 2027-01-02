"""Main view for ThinkWell – UI layout.

The original ``MainView`` class has been replaced by a thin wrapper that
instantiates the unified tabbed dashboard.  The wrapper exists solely for
backward compatibility with imports that expect ``gui.view.main_view.MainView``.
"""

import customtkinter as ctk

# The unified dashboard replaces the old card-based DashboardView. It exposes
# the same ``.dashboard.chat`` attribute that ``gui/app.py`` relies on.
from .unified_dashboard import UnifiedDashboard


class MainView:
    """Thin wrapper that creates the unified dashboard layout.

    ``parent`` is the root ``CTk`` window created in ``gui/app.py``.
    """

    def __init__(self, parent: ctk.CTk):
        # The dashboard handles its own internal layout and callbacks.
        self.dashboard = UnifiedDashboard(parent)
        self.dashboard.pack(fill="both", expand=True)
