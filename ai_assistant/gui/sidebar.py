"""SideBar UI component.

The implementation lives in ``gui.view.sidebar``. This module re-exports it so
legacy imports (``ai_assistant.gui.sidebar.SideBar``) stay in sync with the UI
the app actually launches.
"""

from .view.sidebar import SideBar, MODEL_MAP

__all__ = ["SideBar", "MODEL_MAP"]
