# nosec
# Test the file attachment feature in SideBar.

import os
import pytest
import types
from pathlib import Path

# Import the SideBar class.
import customtkinter as ctk
import types

# Patch CustomTkinter widgets to no‑op dummies for headless testing
ctk.CTkButton = lambda *a, **kw: types.SimpleNamespace(pack=lambda **kw: None, configure=lambda **kw: None)
ctk.CTkLabel = lambda *a, **kw: types.SimpleNamespace(pack=lambda **kw: None)
ctk.CTkOptionMenu = lambda *a, **kw: types.SimpleNamespace(pack=lambda **kw: None)
ctk.CTkEntry = lambda *a, **kw: types.SimpleNamespace(pack=lambda **kw: None, get=lambda: "")
ctk.CTkSwitch = lambda *a, **kw: types.SimpleNamespace(pack=lambda **kw: None, get=lambda: False, select=lambda: None, deselect=lambda: None)

from ai_assistant.gui.sidebar import SideBar

class DummyChatPanel:
    def __init__(self):
        self.history = []
        self.added_messages = []
        self.send_btn = types.SimpleNamespace(configure=lambda **kwargs: None)
        self.message_frame = types.SimpleNamespace(winfo_children=lambda: [])
    def _add_message(self, role, content):
        self.added_messages.append((role, content))
        self.history.append({"role": role, "content": content})

def test_attach_text_file(monkeypatch, tmp_path):
    # Create a temporary text file.
    txt_path = tmp_path / "sample.txt"
    txt_path.write_text("Hello from test file", encoding="utf-8")

    # Monkeypatch the file dialog to return our temp file path.
    monkeypatch.setattr("tkinter.filedialog.askopenfilename", lambda **kwargs: str(txt_path))

    # Create a dummy chat panel and side bar.
    chat = DummyChatPanel()
    sb = SideBar(master=None)  # master not needed for logic
    sb.register_chat_panel(chat)

    # Call the private method (treated as public for testing).
    sb._attach_file()

    # Verify that the text file content was sent as a user message.
    assert chat.added_messages[-1][0] == "user"
    assert "Hello from test file" in chat.added_messages[-1][1]

def test_attach_pdf_file(monkeypatch, tmp_path):
    # Create a dummy PDF file (content irrelevant).
    pdf_path = tmp_path / "sample.pdf"
    pdf_path.write_bytes(b"%PDF-1.4 dummy content")

    # Monkeypatch the file dialog.
    monkeypatch.setattr("tkinter.filedialog.askopenfilename", lambda **kwargs: str(pdf_path))

    # Monkeypatch PDFSummarizer.summarize to return a predictable string.
    class DummySummarizer:
        def summarize(self, path):
            return "[Dummy PDF summary]"
    monkeypatch.setattr("ai_assistant.features.pdf_summarizer.PDFSummarizer", DummySummarizer)

    chat = DummyChatPanel()
    sb = SideBar(master=None)
    sb.register_chat_panel(chat)

    sb._attach_file()

    # Verify that the summarizer output was sent as a user message.
    assert chat.added_messages[-1][0] == "user"
    assert "Dummy PDF summary" in chat.added_messages[-1][1]
