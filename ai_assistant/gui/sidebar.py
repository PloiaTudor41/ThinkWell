"""SideBar UI component.

Provides quick settings for the ThinkWell AI Assistant:
- Theme toggle (Light / Dark) that updates the CustomTkinter appearance.
- Model selector dropdown that lets the user choose between available LLM
  models (e.g., gpt-3.5-turbo, gpt-4o, claude-3-5-sonnet).
- A placeholder button for future features (e.g., clearing conversation).

The sidebar is intentionally compact, using rounded containers and ample
spacing to match the Apple‑inspired design defined in `gui/themes.py`.
"""

import customtkinter as ctk
from .pomodoro_window import open_pomodoro_window
from typing import Callable, Optional

# A small helper to map display names to model identifiers.
MODEL_MAP = {
    "GPT-3.5 Turbo": "gpt-3.5-turbo",
    "GPT-4o": "gpt-4o",
    "Claude 3.5 Sonnet": "claude-3-5-sonnet-20241022",
}


class SideBar(ctk.CTkFrame):
    """Compact sidebar with theme and model controls.

    The sidebar registers a callback with the ``ChatPanel`` so that model changes
    propagate to the active ``AIClient`` instance.
    """

    def __init__(self, master: ctk.CTk, width: int = 200, **kwargs):
        super().__init__(master, width=width, corner_radius=12, **kwargs)
        self._chat_panel: Optional[object] = None
        self._build_ui()

    def _build_ui(self):
        # Title label.
        ctk.CTkLabel(self, text="Settings", font=("Helvetica", 16, "bold")).pack(pady=(12, 8))

        # Theme toggle.
        self.theme_switch = ctk.CTkSwitch(
            self,
            text="Dark Mode",
            command=self._toggle_theme,
        )
        # Initialise switch based on current appearance.
        self.theme_switch.select() if ctk.get_appearance_mode() == "dark" else self.theme_switch.deselect()
        self.theme_switch.pack(pady=8)

        # Model selector dropdown.
        ctk.CTkLabel(self, text="Model:", anchor="w").pack(fill="x", padx=12, pady=(12, 4))
        self.model_var = ctk.StringVar(value=list(MODEL_MAP.keys())[0])
        self.model_dropdown = ctk.CTkOptionMenu(
            self,
            values=list(MODEL_MAP.keys()),
            variable=self.model_var,
            command=self._model_changed,
        )
        self.model_dropdown.pack(fill="x", padx=12, pady=4)

        # Placeholder for additional actions.
        self.clear_btn = ctk.CTkButton(self, text="Clear Conversation", command=self._clear_conversation)
        self.clear_btn.pack(fill="x", padx=12, pady=(24, 8))

    def register_chat_panel(self, chat_panel: object):
        """Store a reference to the ChatPanel so we can call its ``set_model``.
        """
        self._chat_panel = chat_panel

    # ---------------------------------------------------------------------
    # Callbacks
    # ---------------------------------------------------------------------
    def _toggle_theme(self):
        new_mode = "dark" if self.theme_switch.get() else "light"
        ctk.set_appearance_mode(new_mode)
        # Re‑apply the custom colour theme.
        from .themes import DARK_THEME, LIGHT_THEME
        ctk.set_default_color_theme(DARK_THEME if new_mode == "dark" else LIGHT_THEME)

    def _model_changed(self, selection: str):
        model_id = MODEL_MAP.get(selection)
        if self._chat_panel and model_id:
            self._chat_panel.set_model(model_id)

    def _clear_conversation(self):
        # Simple UI‑only clear – the ChatPanel maintains its own history.
        if self._chat_panel and hasattr(self._chat_panel, "history"):
            self._chat_panel.history.clear()
            # Remove all message widgets from the chat panel.
            for widget in self._chat_panel.message_frame.winfo_children():
                widget.destroy()
