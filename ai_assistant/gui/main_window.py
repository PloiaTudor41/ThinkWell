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


class MainWindow:
    """Container that assembles the sidebar and chat panel.

    `parent` is the root `CTk` window created in `app.py`.
    """

    def __init__(self, parent: ctk.CTk):
        # Set a consistent background colour from the theme.

        # Use a top‑level frame to hold the two main sections.
        self.container = ctk.CTkFrame(parent, corner_radius=12)
        self.container.pack(fill="both", expand=True, padx=12, pady=12)

        # Left sidebar – fixed width, contains settings and navigation.
        self.sidebar = SideBar(self.container, width=200)
        self.sidebar.pack(side="left", fill="y", padx=(0, 8), pady=4)

        # Right chat area – expands to fill remaining space.
        self.chat = ChatPanel(self.container)
        self.chat.pack(side="right", fill="both", expand=True, padx=(8, 0), pady=4)

        # Optionally, connect the sidebar controls to the chat panel (e.g., model
        # selector, theme toggle). The sidebar will expose callbacks that the
        # ChatPanel can subscribe to.
        self.sidebar.register_chat_panel(self.chat)
