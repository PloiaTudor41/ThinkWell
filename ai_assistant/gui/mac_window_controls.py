"""mac_window_controls – adds native‑looking traffic‑light window buttons on macOS.

This module provides a small helper ``install_traffic_light_controls(root)`` that:
1. Calls ``root.overrideredirect(True)`` to hide the default title bar.
2. Adds a top‑level ``CTkFrame`` with three tiny colored ``Canvas`` circles
   (red, yellow, green) that mimic the macOS window controls.
3. Binds the buttons to standard actions: close, minimize, and zoom (fullscreen).

The implementation uses only CustomTkinter and the standard Tkinter ``wm``
commands, so it works without additional native libraries. On non‑macOS
platforms the function is a no‑op.
"""

import sys
import customtkinter as ctk


def _create_button(parent, color, command):
    """Create a square button with a colored circle.

    Parameters
    ----------
    parent : CTkFrame
        Container for the button.
    color : str
        Hex colour for the circle (e.g., '#FF5F57').
    command : callable
        Function to invoke when the button is clicked.
    """
    btn = ctk.CTkButton(
        parent,
        width=12,
        height=12,
        corner_radius=6,
        fg_color=color,
        hover_color=color,
        text="",
        command=command,
    )
    btn.pack(side="left", padx=4)
    return btn


def install_traffic_light_controls(root: ctk.CTk):
    """Install a custom title bar with macOS traffic‑light buttons.

    This function only runs on macOS. It hides the native title bar, adds a
    custom ``CTkFrame`` at the top of the window, and populates it with three
    colored buttons that trigger the appropriate window manager actions.
    """
    if sys.platform != "darwin":
        return

    # Hide the default title bar.
    root.overrideredirect(True)

    # Create a container for the custom title bar.
    title_bar = ctk.CTkFrame(root, height=24, corner_radius=0)
    title_bar.pack(fill="x", side="top")

    # Traffic‑light button actions.
    def close():
        root.destroy()

    def minimize():
        root.iconify()

    def zoom():
        # Toggle full‑screen (macOS “zoom”).
        root.attributes("-fullscreen", not root.attributes("-fullscreen"))

    # Add the three buttons.
    _create_button(title_bar, "#FF5F57", close)   # Red – close
    _create_button(title_bar, "#FFBD2E", minimize)  # Yellow – minimize
    _create_button(title_bar, "#28C940", zoom)   # Green – zoom/full‑screen

    # Allow dragging the window by the title bar.
    def start_move(event):
        root.x = event.x_root
        root.y = event.y_root

    def do_move(event):
        deltax = event.x_root - root.x
        deltay = event.y_root - root.y
        new_x = root.winfo_x() + deltax
        new_y = root.winfo_y() + deltay
        root.geometry(f"+{new_x}+{new_y}")
        root.x = event.x_root
        root.y = event.y_root

    title_bar.bind("<ButtonPress-1>", start_move)
    title_bar.bind("<B1-Motion>", do_move)

    # Ensure the rest of the UI is placed below the title bar.
    # Existing widgets are already packed after this function runs.
    return title_bar
