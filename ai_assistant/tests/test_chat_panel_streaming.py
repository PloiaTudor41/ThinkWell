# nosec
"""Integration test for ChatPanel streaming replies (dummy provider, no network).

The panel hands replies back to the UI via ``widget.after`` from a worker
thread, which requires the main thread to be inside ``mainloop()`` – exactly
how the real app runs. So this test drives a short mainloop and polls from
scheduled callbacks instead of pumping ``update()`` manually.
"""

import threading
import time

import customtkinter as ctk

from ai_assistant.ai.ai_client import AIClient
from ai_assistant.gui.view import chat_panel as cp_mod
from ai_assistant.gui.view.chat_panel import ChatPanel


def _wait_for(root, panel, predicate, timeout_s=10.0):
    """Run the mainloop until ``predicate()`` is true (or timeout).

    Returns True if the predicate became true in time.
    """
    done = threading.Event()

    def poll():
        if predicate():
            done.set()
            root.quit()
            return
        root.after(25, poll)

    def guard():
        if not done.is_set():
            root.quit()

    root.after(25, poll)
    root.after(int(timeout_s * 1000), guard)
    root.mainloop()
    return done.is_set()


def test_chat_panel_streams_reply_into_bubble(monkeypatch):
    # Isolate persistence/telemetry so the test never touches real user data.
    monkeypatch.setattr(cp_mod, "load_history", lambda: [])
    monkeypatch.setattr(cp_mod, "add_message", lambda msg: None)
    monkeypatch.setattr(cp_mod, "record_telemetry", lambda *a, **k: None)
    monkeypatch.setattr(
        ChatPanel,
        "_load_user_preferences",
        lambda self: setattr(self, "_tts_enabled", False),
    )

    root = ctk.CTk()
    try:
        panel = ChatPanel(root)
        # conftest strips GEMINI_API_KEY for every test → dummy provider.
        panel.ai_client = AIClient()
        assert panel.ai_client.provider == "dummy"

        panel.submit_message("hello")

        def assistant_count():
            return len([m for m in panel.history if m["role"] == "assistant"])

        finalized = _wait_for(
            root, panel, lambda: assistant_count() == 1 and str(panel.send_btn.cget("state")) == "normal"
        )
        assert finalized, "streamed reply was not finalised in time"
        assert panel.history[-1]["content"] == "[Dummy AI response]"

        # A second submit must still work (button re-enabled, state clean).
        panel.submit_message("again")
        finalized = _wait_for(
            root, panel, lambda: assistant_count() == 2 and str(panel.send_btn.cget("state")) == "normal"
        )
        assert finalized, "second streamed reply was not finalised in time"
        assert assistant_count() == 2
    finally:
        root.destroy()
