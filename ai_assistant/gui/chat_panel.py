"""ChatPanel UI component.

The implementation lives in ``gui.view.chat_panel``. This module re-exports it so
legacy imports stay in sync with the panel used by the dashboard.
"""

from .view.chat_panel import ChatPanel

__all__ = ["ChatPanel"]
