"""Legacy wrapper for backward compatibility.

The original ChatPanel implementation lives in ``ai_assistant.gui.view.chat_panel``.
This module re‑exports the class so imports like ``from ai_assistant.view.chat_panel import ChatPanel``
continue to work.
"""

from ai_assistant.gui.view.chat_panel import ChatPanel  # noqa: F401
