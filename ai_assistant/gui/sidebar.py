"""Deprecated wrapper for Backward compatibility.

The original ``SideBar`` class was moved to ``gui.view.sidebar`` as part of the MVC refactor.
This module re‑exports the class so existing imports continue to work without modification.
"""

from ..view.sidebar import SideBar  # noqa: F401
