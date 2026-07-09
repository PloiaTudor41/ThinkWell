# nosec
# Test that the Voice Input button is disabled when speech_recognition is missing.

import builtins
import pytest
import customtkinter as ctk

import importlib, customtkinter
importlib.reload(customtkinter)
from ai_assistant.gui.sidebar import SideBar


def test_voice_input_button_disabled_when_dependency_missing(monkeypatch):
    # Mock import to raise ImportError for speech_recognition.
    original_import = builtins.__import__

    def import_mock(name, globals=None, locals=None, fromlist=(), level=0):
        if name == "speech_recognition":
            raise ImportError("mock missing speech_recognition")
        return original_import(name, globals, locals, fromlist, level)

    monkeypatch.setattr(builtins, "__import__", import_mock)
    # Create a SideBar instance (master=None is fine for logic).
    sb = SideBar(master=None)
    # The voice button should be disabled.
    state = sb.voice_btn._config.get("state")
    assert state == "disabled"
