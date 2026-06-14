"""Application entry point for the ThinkWell AI Assistant.

This module sets up the CustomTkinter environment, applies the Apple-inspired
theme, and launches the main window. The goal is to give the UI a clean,
macOS-like look with rounded corners, soft colour palettes, and generous
spacing.
"""

import customtkinter as ctk
from pathlib import Path

# Import the theme dictionaries we defined.
from .themes import LIGHT_THEME, DARK_THEME

# Determine initial appearance mode. Respect the user's configured theme in the
# Config class if present; otherwise default to light.
try:
    from ..config import Config
    _initial_mode = "dark" if getattr(Config, "THEME", "light").lower() == "dark" else "light"
except Exception:
    _initial_mode = "light"

# Apply appearance mode and custom colour theme.
ctk.set_appearance_mode(_initial_mode)
if _initial_mode == "dark":
    ctk.set_default_color_theme("blue")
else:
    ctk.set_default_color_theme("blue")

# Create the root window with a modern rounded style.
root = ctk.CTk()
root.title("ThinkWell AI Assistant")
# macOS window size recommendation.
root.geometry("960x640")

# Import and instantiate the main window layout.
from .main_window import MainWindow

# Attach the main UI components to the root.
MainWindow(root)

# Start the UI event loop.
print("Launching GUI...")
root.mainloop()
