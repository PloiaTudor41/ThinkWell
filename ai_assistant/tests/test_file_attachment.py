# nosec
# Test the file attachment feature in SideBar.

import types
from pathlib import Path

import customtkinter as ctk

from ai_assistant.gui.view.sidebar import SideBar


class DummyChatPanel:
    def __init__(self):
        self.history = []
        self.added_messages = []
        self.send_btn = types.SimpleNamespace(configure=lambda **kwargs: None)
        self.message_frame = types.SimpleNamespace(winfo_children=lambda: [])

    def _add_message(self, role, content):
        self.added_messages.append((role, content))
        self.history.append({"role": role, "content": content})

    def submit_message(self, user_text, *, apply_template=True):
        self._add_message("user", user_text)


def test_attach_text_file(monkeypatch, tmp_path):
    txt_path = tmp_path / "sample.txt"
    txt_path.write_text("Hello from test file", encoding="utf-8")
    monkeypatch.setattr("ai_assistant.gui.view.sidebar.open_file", lambda **kwargs: txt_path)

    root = ctk.CTk()
    try:
        chat = DummyChatPanel()
        sb = SideBar(master=root)
        sb.register_chat_panel(chat)
        sb._attach_file()
        assert chat.added_messages[-1][0] == "user"
        assert "Hello from test file" in chat.added_messages[-1][1]
    finally:
        root.destroy()


def test_attach_pdf_file(monkeypatch, tmp_path):
    pdf_path = tmp_path / "sample.pdf"
    pdf_path.write_bytes(b"%PDF-1.4 dummy content")
    monkeypatch.setattr("ai_assistant.gui.view.sidebar.open_file", lambda **kwargs: pdf_path)

    class DummySummarizer:
        def summarize(self, path):
            return "[Dummy PDF summary]"

    monkeypatch.setattr("ai_assistant.features.pdf_summarizer.PDFSummarizer", DummySummarizer)

    root = ctk.CTk()
    try:
        chat = DummyChatPanel()
        sb = SideBar(master=root)
        sb.register_chat_panel(chat)
        sb._attach_file()
        assert chat.added_messages[-1][0] == "user"
        assert "Dummy PDF summary" in chat.added_messages[-1][1]
    finally:
        root.destroy()
