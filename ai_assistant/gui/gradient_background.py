"""Full-area vertical gradient backdrop for the main window."""

from __future__ import annotations

import tkinter as tk

import customtkinter as ctk

from .color_utils import mix_hex
from .themes import (
    DARK_BG_BOTTOM,
    DARK_BG_TOP,
    LIGHT_BG_BOTTOM,
    LIGHT_BG_TOP,
)


class GradientBackground(ctk.CTkFrame):
    """Paints a smooth vertical gradient that adapts to light / dark mode."""

    def __init__(
        self,
        master,
        light_top: str = LIGHT_BG_TOP,
        light_bottom: str = LIGHT_BG_BOTTOM,
        dark_top: str = DARK_BG_TOP,
        dark_bottom: str = DARK_BG_BOTTOM,
        steps: int = 72,
        **kwargs,
    ):
        super().__init__(master, fg_color="transparent", **kwargs)
        self._light_top = light_top
        self._light_bottom = light_bottom
        self._dark_top = dark_top
        self._dark_bottom = dark_bottom
        self._steps = steps
        self._canvas = tk.Canvas(self, highlightthickness=0, bd=0, borderwidth=0)
        self._canvas.place(x=0, y=0, relwidth=1, relheight=1)
        self._canvas.bind("<Configure>", self._redraw)
        self.bind("<Configure>", self._redraw)

    def _colors(self) -> tuple[str, str]:
        if str(ctk.get_appearance_mode()).lower() == "dark":
            return self._dark_top, self._dark_bottom
        return self._light_top, self._light_bottom

    def _redraw(self, _event=None) -> None:
        width = self.winfo_width()
        height = self.winfo_height()
        if width < 2 or height < 2:
            return

        top, bottom = self._colors()
        self._canvas.delete("all")
        self._canvas.configure(bg=top)
        bands = min(self._steps, max(height, 1))
        for index in range(bands):
            ratio = index / max(bands - 1, 1)
            color = mix_hex(top, bottom, ratio)
            y0 = int(height * index / bands)
            y1 = int(height * (index + 1) / bands) + 1
            self._canvas.create_rectangle(0, y0, width, y1, outline=color, fill=color)

    def refresh(self) -> None:
        self._redraw()
 