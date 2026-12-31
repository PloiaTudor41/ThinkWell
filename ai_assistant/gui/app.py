"""Application entry point for the ThinkWell AI Assistant.

This module sets up the CustomTkinter environment, applies the Apple-inspired
theme, and launches the main window. The goal is to give the UI a clean,
macOS-like look with rounded corners, soft colour palettes, and generous
spacing.
"""

import sys, importlib, importlib.util, os
# Try to import the real CustomTkinter library from site‑packages.
# If a local stub named ``customtkinter`` exists in the project directory it will be
# shadowed by the pip‑installed package. We explicitly look for the site‑package
# location and fall back to the stub only when the real library cannot be found.
_spec = importlib.util.find_spec('customtkinter')
if _spec and _spec.origin and 'site-packages' in _spec.origin:
    # Real library found – import it normally.
    import importlib
    ctk = importlib.import_module('customtkinter')
    # Ensure the real library is the one used by the rest of the code.
    sys.modules['customtkinter'] = ctk
else:
    # No real library – raise an informative error so the user can install it.
    raise ImportError('CustomTkinter library not found. Please install it with "pip install customtkinter" and remove any local "customtkinter" stub folder from the project.')
from pathlib import Path

# Import the theme dictionaries we defined.
from .themes import LIGHT_THEME, DARK_THEME

# Determine initial appearance mode. Respect the user's configured theme in the
# Config class if present; otherwise default to light. Additionally, load any
# persisted user settings (appearance mode, accent colour, selected model) via
# SettingsService. This ensures the UI reflects the user's preferences on each
# launch.
from ..services.settings_service import SettingsService
from ..database.database import Database

# Load persisted settings.
_settings_db = Database()
_settings = SettingsService(_settings_db)
# Appearance mode (light/dark).
_user_mode = _settings.get("appearance_mode")
if _user_mode in ("light", "dark"):
    _initial_mode = _user_mode
else:
    try:
        from ..config import THEME
        _initial_mode = "dark" if getattr(THEME, "upper", lambda: "").upper() == "DARK" else "light"
    except Exception:
        _initial_mode = "light"
# Accent colour – will be applied later after setting the appearance mode.
_user_accent = _settings.get("accent_color")
# Selected model – stored for later use when initializing ChatPanel.
# Try persisted setting first; if missing, fall back to GEMINI_MODEL env var (or default).
_selected_model = _settings.get("selected_model") or os.getenv("GEMINI_MODEL")
# (Removed redundant Config fallback – persistence logic above handles appearance mode)

# Apply appearance mode and custom colour theme using the new theme manager.
from .theme_manager import apply_theme, register_gradient_root
from .gradient_background import GradientBackground
from .gradient_styles import apply_gradient_styles

apply_theme(_initial_mode)

# Create the root window with a modern rounded style.
root = ctk.CTk()
root.title("ThinkWell AI Assistant")
root.geometry("1080x720")
root.minsize(920, 620)

backdrop = GradientBackground(root)
backdrop.pack(fill="both", expand=True)
register_gradient_root(backdrop)

from .main_window import MainWindow

main_win = MainWindow(backdrop)
# expose the ChatPanel for model selection logic used later
main_win.chat = main_win.dashboard.chat
apply_gradient_styles(backdrop)

# Apply persisted model selection if available.
if _selected_model:
    try:
        main_win.chat.set_model(_selected_model)
    except Exception as e:
        print(f"Failed to apply persisted model: {e}")

# Start the UI event loop.
print("Launching GUI...")
root.mainloop()
