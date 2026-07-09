"""Apply gradient corner styling across the widget tree."""

from __future__ import annotations

import customtkinter as ctk

from .color_utils import button_gradient_corners, surface_gradient_corners
from .gradient_background import GradientBackground
from .themes import (
    DARK_PRIMARY,
    DARK_PRIMARY_DEEP,
    DARK_SURFACE,
    DARK_SURFACE_BOTTOM,
    DARK_SURFACE_ELEVATED,
    DARK_SURFACE_ELEVATED_BOTTOM,
    LIGHT_PRIMARY,
    LIGHT_PRIMARY_DEEP,
    LIGHT_SURFACE,
    LIGHT_SURFACE_BOTTOM,
)


def _button_corners() -> list:
    return button_gradient_corners(
        LIGHT_PRIMARY,
        LIGHT_PRIMARY_DEEP,
        DARK_PRIMARY,
        DARK_PRIMARY_DEEP,
    )


def _card_corners() -> list:
    return surface_gradient_corners(
        LIGHT_SURFACE,
        LIGHT_SURFACE_BOTTOM,
        DARK_SURFACE_ELEVATED,
        DARK_SURFACE_ELEVATED_BOTTOM,
    )


def _sidebar_corners() -> list:
    return surface_gradient_corners(
        LIGHT_SURFACE,
        LIGHT_SURFACE_BOTTOM,
        DARK_SURFACE,
        DARK_SURFACE_BOTTOM,
    )


def apply_gradient_styles(widget) -> None:
    """Walk ``widget`` and children, adding depth via corner gradients."""
    if isinstance(widget, GradientBackground):
        widget.refresh()
        return

    if isinstance(widget, ctk.CTkButton):
        try:
            widget.configure(background_corner_colors=_button_corners())
        except Exception:
            pass
    elif isinstance(widget, ctk.CTkFrame):
        fg = widget.cget("fg_color")
        if fg not in (None, "transparent"):
            radius = widget.cget("corner_radius")
            if radius and int(radius) > 0:
                width = widget.cget("width")
                corners = _sidebar_corners() if width and int(width) <= 220 else _card_corners()
                try:
                    widget.configure(background_corner_colors=corners)
                except Exception:
                    pass

    for child in widget.winfo_children():
        apply_gradient_styles(child)
