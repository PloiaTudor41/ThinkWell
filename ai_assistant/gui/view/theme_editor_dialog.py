import customtkinter as ctk
from ai_assistant.services.settings_service import SettingsService
from ai_assistant.database.database import Database

class ThemeEditorDialog(ctk.CTkToplevel):
    """Simple dialog that lets the user pick theme customisation options.

    - Accent colour (uses CustomTkinter's colour picker).
    - Light/Dark mode toggle.
    - Font‑scale (CustomTkinter widget scaling).
    The chosen values are saved via ``SettingsService`` so they survive app restarts.
    """

    def __init__(self, master: ctk.CTk, *args, **kwargs):
        super().__init__(master, *args, **kwargs)
        self.title("Custom Theme Editor")
        self.geometry("300x250")
        self.resizable(False, False)

        # Load current settings.
        db = Database()
        self.settings = SettingsService(db)
        self.accent = self.settings.get("accent_color")
        self.appearance = self.settings.get("appearance_mode", "light")
        self.font_scale = float(self.settings.get("font_scale", "1.0"))

        # Accent colour button.
        self.accent_btn = ctk.CTkButton(self, text="Pick Accent Colour", command=self._pick_accent)
        self.accent_btn.pack(fill="x", padx=20, pady=10)

        # Light/Dark switch.
        self.mode_switch = ctk.CTkSwitch(self, text="Dark Mode", command=self._toggle_mode)
        self.mode_switch.pack(fill="x", padx=20, pady=10)
        if self.appearance == "dark":
            self.mode_switch.select()
        else:
            self.mode_switch.deselect()

        # Font‑scale slider.
        self.scale_slider = ctk.CTkSlider(self, from_=0.8, to=1.5, number_of_steps=14, command=self._scale_changed)
        self.scale_slider.set(self.font_scale)
        self.scale_slider.pack(fill="x", padx=20, pady=10)

        # Close button.
        self.close_btn = ctk.CTkButton(self, text="Close", command=self.destroy)
        self.close_btn.pack(fill="x", padx=20, pady=10)

    def _pick_accent(self):
        try:
            colour = ctk.CTkColorPicker.get_color()
        except Exception:
            colour = "#FF5733"  # fallback
        if colour:
            self.accent = colour
            custom_theme = {"color": {"theme": "custom", "accent": colour, "button_bg": colour, "button_fg": "#FFFFFF", "corner_radius": 12}}
            ctk.set_default_color_theme(custom_theme)
            self.settings.set("accent_color", colour)

    def _toggle_mode(self):
        new_mode = "dark" if self.mode_switch.get() else "light"
        ctk.set_appearance_mode(new_mode)
        self.settings.set("appearance_mode", new_mode)

    def _scale_changed(self, val):
        # ``val`` is a string representation of the float.
        try:
            scale = float(val)
            ctk.set_widget_scaling(scale)
            self.settings.set("font_scale", str(scale))
        except Exception as e:
            print(f"Failed to apply font scale: {e}")
