# nosec
# Test export_conversation method of ChatPanel

import os
import pytest
import customtkinter as ctk
from pathlib import Path

from ai_assistant.gui.view.chat_panel import ChatPanel

def test_export_creates_file(tmp_path, monkeypatch):
    # Set up a temporary data directory to avoid polluting repo
    data_dir = Path(__file__).resolve().parents[2] / "data"
    monkeypatch.setattr('pathlib.Path', lambda *args, **kwargs: tmp_path)
    # Create a root Tk window (headless mode is fine for the test)
    root = ctk.CTk()
    try:
        panel = ChatPanel(root)
        # Simulate a short history
        panel.history = [
            {"role": "user", "content": "Hello"},
            {"role": "assistant", "content": "Hi there!"},
        ]
        # Call export
        panel.export_conversation()
        # Find the generated markdown file in the temporary directory
        md_files = list(tmp_path.glob('conversation_*.md'))
        assert len(md_files) == 1
        content = md_files[0].read_text(encoding='utf-8')
        assert "User:" in content or "Assistant:" in content
    finally:
        root.destroy()
