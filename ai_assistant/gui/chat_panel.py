"""Deprecated wrapper for Backward compatibility.

The original ``ChatPanel`` class now resides in ``gui.view.chat_panel``.
This thin wrapper re‑exports the class so legacy imports keep working.
"""

from ..view.chat_panel import ChatPanel  # noqa: F401
