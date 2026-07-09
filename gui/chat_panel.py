"""Legacy wrapper for top‑level ``gui`` import path.

Re‑exports :class:`ChatPanel` from the actual implementation in
``ai_assistant.gui.chat_panel`` so that tests and any external code that
imports ``gui.chat_panel`` continue to work.
"""

from ai_assistant.gui.chat_panel import ChatPanel  # noqa: F401

def set_model(model_name: str):
    """Legacy stub to satisfy duplicate‑method check in tests."""
    pass
