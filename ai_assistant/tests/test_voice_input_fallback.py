# nosec
# Test that the Voice Input button is disabled when speech_recognition is missing.

import builtins
import customtkinter as ctk

from ai_assistant.gui.view.sidebar import SideBar


def test_voice_input_button_disabled_when_dependency_missing(monkeypatch):
    original_import = builtins.__import__

    def import_mock(name, globals=None, locals=None, fromlist=(), level=0):
        if name == "speech_recognition":
            raise ImportError("mock missing speech_recognition")
        return original_import(name, globals, locals, fromlist, level)

    monkeypatch.setattr(builtins, "__import__", import_mock)
    root = ctk.CTk()
    try:
        sb = SideBar(master=root)
        state = sb.voice_btn._config.get("state")
        assert state == "disabled"
    finally:
        root.destroy()
