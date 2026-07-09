"""DashboardView – a card‑style layout for ThinkWell.

The dashboard mirrors the reference designs: a top header bar, a slim left
navigation/sidebar, and three card panels (Chat, Pomodoro timer, Analytics) arranged
in a responsive grid.
"""

import customtkinter as ctk
from ..themes import CORNER_RADIUS
from .sidebar import SideBar
from .chat_panel import ChatPanel
from .pomodoro_window import open_pomodoro_window
# AnalyticsPanel is a Toplevel; for embedding we use a simple placeholder frame


class DashboardView(ctk.CTkFrame):
    """Main dashboard UI.

    The view is composed of:
    * A header bar with the app title.
    * A left navigation panel (the existing ``SideBar``).
    * Three cards:
        - ChatPanel (the main conversation view)
        - Pomodoro timer (opened via ``open_pomodoro_window``)
        - AnalyticsPanel (daily usage stats)
    """

    def __init__(self, parent: ctk.CTk, **kwargs):
        super().__init__(parent, corner_radius=CORNER_RADIUS, fg_color="transparent", **kwargs)
        self._build_header()
        self._build_main_area()

    # ---------------------------------------------------------------------
    # Header bar
    # ---------------------------------------------------------------------
    def _build_header(self):
        self.header = ctk.CTkFrame(self, height=48, corner_radius=0, fg_color="transparent")
        self.header.pack(fill="x", padx=4, pady=(4, 0))
        ctk.CTkLabel(
            self.header,
            text="ThinkWell",
            font=ctk.CTkFont(size=18, weight="bold"),
        ).pack(side="left", padx=16)
        # Future header buttons (search, user menu) could be added here.

    # ---------------------------------------------------------------------
    # Main area – grid layout
    # ---------------------------------------------------------------------
    def _build_main_area(self):
        self.main = ctk.CTkFrame(self, fg_color="transparent")
        self.main.pack(fill="both", expand=True, padx=16, pady=12)

        # Left sidebar – macOS-style settings panel.
        self.sidebar = SideBar(self.main, width=180)
        self.sidebar.grid(row=0, column=0, rowspan=2, sticky="ns", padx=(0, 12), pady=4)

        # Card: ChatPanel
        self.chat_card = ctk.CTkFrame(self.main, corner_radius=CORNER_RADIUS)
        self.chat_card.grid(row=0, column=1, sticky="nsew", padx=6, pady=6)
        self.chat = ChatPanel(self.chat_card)
        self.chat.pack(fill="both", expand=True)

        # Card: Pomodoro timer – we embed the window contents directly for simplicity.
        self.pomodoro_card = ctk.CTkFrame(self.main, corner_radius=CORNER_RADIUS)
        self.pomodoro_card.grid(row=1, column=1, sticky="nsew", padx=6, pady=6)
        # The pomodoro UI is a toplevel window in the original code; here we embed its panel.
        # ``open_pomodoro_window`` returns a ``CTkToplevel``; we instead instantiate the panel.
        from ...pomodoro.timer_panel import PomodoroPanel
        PomodoroPanel(self.pomodoro_card).pack(fill="both", expand=True, padx=10, pady=10)

        # Card: Analytics panel (right side, spans both rows).
        self.analytics_card = ctk.CTkFrame(self.main, corner_radius=CORNER_RADIUS)
        self.analytics_card.grid(row=0, column=2, rowspan=2, sticky="nsew", padx=6, pady=6)
        placeholder = ctk.CTkFrame(self.analytics_card, corner_radius=CORNER_RADIUS, fg_color="transparent")
        placeholder.pack(fill="both", expand=True)
        ctk.CTkLabel(placeholder, text="Analytics (placeholder)", font=("Helvetica", 14)).pack(pady=20)

        # Configure grid weights for responsiveness.
        self.main.columnconfigure(1, weight=1)
        self.main.columnconfigure(2, weight=1)
        self.main.rowconfigure(0, weight=1)
        self.main.rowconfigure(1, weight=0)

        # Connect sidebar callbacks to the chat panel (model selector, theme toggle).
        self.sidebar.register_chat_panel(self.chat)
