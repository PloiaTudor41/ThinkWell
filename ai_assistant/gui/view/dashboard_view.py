"""DashboardView – a card‑style layout for ThinkWell.

The dashboard mirrors the reference designs: a top header bar, a slim left
navigation/sidebar, and three card panels (Chat, Pomodoro timer, Analytics) arranged
in a responsive grid.
"""

import customtkinter as ctk
from ..themes import (
    CORNER_RADIUS,
    DARK_TEXT_MUTED,
    LIGHT_TEXT_MUTED,
)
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
        self.header = ctk.CTkFrame(self, height=56, corner_radius=0, fg_color="transparent")
        self.header.pack(fill="x", padx=4, pady=(6, 0))

        traffic_lights = ctk.CTkFrame(self.header, fg_color="transparent", corner_radius=0)
        traffic_lights.pack(side="left", padx=(18, 10), pady=16)
        for color in ("#FF5F57", "#FFBD2E", "#28C840"):
            ctk.CTkLabel(
                traffic_lights,
                text="",
                width=12,
                height=12,
                corner_radius=6,
                fg_color=color,
            ).pack(side="left", padx=(0, 7))

        title_stack = ctk.CTkFrame(self.header, fg_color="transparent", corner_radius=0)
        title_stack.pack(side="left", fill="y", pady=(8, 6))
        ctk.CTkLabel(
            title_stack,
            text="ThinkWell",
            font=ctk.CTkFont(size=18, weight="bold"),
            anchor="w",
        ).pack(fill="x")
        ctk.CTkLabel(
            title_stack,
            text="Focus workspace",
            font=ctk.CTkFont(size=11),
            text_color=[LIGHT_TEXT_MUTED, DARK_TEXT_MUTED],
            anchor="w",
        ).pack(fill="x")

    # ---------------------------------------------------------------------
    # Main area – grid layout
    # ---------------------------------------------------------------------
    def _build_main_area(self):
        self.main = ctk.CTkFrame(self, fg_color="transparent")
        self.main.pack(fill="both", expand=True, padx=18, pady=(8, 18))

        # Left sidebar – macOS-style settings panel.
        self.sidebar = SideBar(self.main, width=210)
        self.sidebar.grid(row=0, column=0, rowspan=2, sticky="ns", padx=(0, 14), pady=4)

        # Card: ChatPanel
        self.chat_card = ctk.CTkFrame(self.main, corner_radius=CORNER_RADIUS, border_width=1)
        self.chat_card.grid(row=0, column=1, sticky="nsew", padx=6, pady=6)
        self.chat = ChatPanel(self.chat_card, fg_color="transparent", border_width=0)
        self.chat.pack(fill="both", expand=True, padx=2, pady=2)

        # Card: Pomodoro timer – we embed the window contents directly for simplicity.
        self.pomodoro_card = ctk.CTkFrame(self.main, corner_radius=CORNER_RADIUS, border_width=1)
        self.pomodoro_card.grid(row=1, column=1, sticky="nsew", padx=6, pady=6)
        # The pomodoro UI is a toplevel window in the original code; here we embed its panel.
        # ``open_pomodoro_window`` returns a ``CTkToplevel``; we instead instantiate the panel.
        from ...pomodoro.timer_panel import PomodoroPanel
        PomodoroPanel(self.pomodoro_card, fg_color="transparent", border_width=0).pack(
            fill="both", expand=True, padx=12, pady=12
        )

        # Card: Analytics panel (right side, spans both rows).
        self.analytics_card = ctk.CTkFrame(self.main, corner_radius=CORNER_RADIUS, border_width=1)
        self.analytics_card.grid(row=0, column=2, rowspan=2, sticky="nsew", padx=6, pady=6)
        placeholder = ctk.CTkFrame(self.analytics_card, corner_radius=CORNER_RADIUS, fg_color="transparent")
        placeholder.pack(fill="both", expand=True, padx=18, pady=18)
        ctk.CTkLabel(
            placeholder,
            text="Today",
            font=ctk.CTkFont(size=18, weight="bold"),
            anchor="w",
        ).pack(fill="x")
        ctk.CTkLabel(
            placeholder,
            text="Current session",
            font=ctk.CTkFont(size=12),
            text_color=[LIGHT_TEXT_MUTED, DARK_TEXT_MUTED],
            anchor="w",
        ).pack(fill="x", pady=(2, 16))
        for title, value in (
            ("Messages", "0"),
            ("Characters", "0"),
            ("Estimated cost", "$0.0000"),
        ):
            row = ctk.CTkFrame(placeholder, fg_color="transparent", corner_radius=0)
            row.pack(fill="x", pady=6)
            ctk.CTkLabel(
                row,
                text=title,
                text_color=[LIGHT_TEXT_MUTED, DARK_TEXT_MUTED],
                anchor="w",
            ).pack(side="left")
            ctk.CTkLabel(
                row,
                text=value,
                font=ctk.CTkFont(size=13, weight="bold"),
                anchor="e",
            ).pack(side="right")

        # Configure grid weights for responsiveness.
        self.main.columnconfigure(1, weight=1)
        self.main.columnconfigure(2, weight=1)
        self.main.rowconfigure(0, weight=1)
        self.main.rowconfigure(1, weight=0)

        # Connect sidebar callbacks to the chat panel (model selector, theme toggle).
        self.sidebar.register_chat_panel(self.chat)
        self.chat.register_sidebar(self.sidebar)
