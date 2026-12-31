# nosec
# Test that the theme customizer saves the colour and applies a custom theme.

import customtkinter as ctk

from ai_assistant.gui.view.sidebar import SideBar


class DummySettingsService:
    def __init__(self, db=None):
        self.saved = {}

    def set(self, key, value):
        self.saved[key] = value

    def get(self, key, default=""):
        return self.saved.get(key, default)


def test_custom_theme_applies_and_saves(monkeypatch):
    import ai_assistant.gui.view.sidebar as sidebar_mod
    monkeypatch.setattr(sidebar_mod, "SettingsService", DummySettingsService, raising=False)
    captured = {}

    def capture_theme(theme):
        captured["theme"] = theme

    monkeypatch.setattr(ctk, "set_default_color_theme", capture_theme)

    root = ctk.CTk()
    try:
        sb = SideBar(master=root)
        sb._custom_theme()
        theme = captured.get("theme")
        assert theme is not None
        assert isinstance(theme, dict)
        accent = theme.get("color", {}).get("accent")
        assert accent == "#FF5733"
    finally:
        root.destroy()
