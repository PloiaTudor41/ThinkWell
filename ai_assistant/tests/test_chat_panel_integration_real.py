# nosec
# Integration test for ChatPanel UI (basic sanity check)

import pytest
import customtkinter as ctk

from ai_assistant.gui.chat_panel import ChatPanel

@pytest.mark.skipif(not hasattr(ctk, "CTk"), reason="CustomTkinter not available")
def test_chat_panel_add_message():
    # Create a root window (will not be shown in CI)
    root = ctk.CTk()
    try:
        panel = ChatPanel(root)
        # Add a user message – this should create a label widget inside message_frame
        panel._add_message("user", "Hello world")
        # Verify that at least one child widget (the bubble) exists
        children = panel.message_frame.winfo_children()
        assert len(children) > 0
    finally:
        # Ensure the Tkinter loop is cleaned up
        root.destroy()
