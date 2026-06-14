"""Apple‑inspired theme definitions for the CustomTkinter UI.

The original project used a very minimal placeholder. This file now provides
two ready‑to‑use palettes – a light, macOS‑style theme and a dark variant
that mimics the macOS Dark Appearance.  The colors are chosen to be high
contrast while keeping the soft, rounded aesthetic.
"""

# Primary colour palette – macOS system blue
MACOS_BLUE = "#0A84FF"
MACOS_BLUE_DARK = "#0A84FF"

# Backgrounds
LIGHT_BG = "#F2F2F2"  # subtle off‑white, close to macOS window background
DARK_BG = "#1C1C1E"   # macOS Dark Appearance base color

# Text colours
LIGHT_TEXT = "#000000"
DARK_TEXT = "#FFFFFF"

# Accent colours (used for buttons, selections, etc.)
ACCENT_LIGHT = MACOS_BLUE
ACCENT_DARK = MACOS_BLUE_DARK

# Rounded corner radius – CustomTkinter uses integer pixel values
CORNER_RADIUS = 12

# Helper dictionaries that CustomTkinter expects when configuring appearance.
# These can be applied via `customtkinter.set_appearance_mode` and
# `customtkinter.set_default_color_theme`.

LIGHT_THEME = {
    "color": {
        "theme": "light",
        "bg": LIGHT_BG,
        "fg": LIGHT_TEXT,
        "accent": ACCENT_LIGHT,
        "button_bg": ACCENT_LIGHT,
        "button_fg": "#FFFFFF",
        "progress_bg": "#E5E5E5",
        "border_color": "#D1D1D6",
        "corner_radius": CORNER_RADIUS,
    }
}

DARK_THEME = {
    "color": {
        "theme": "dark",
        "bg": DARK_BG,
        "fg": DARK_TEXT,
        "accent": ACCENT_DARK,
        "button_bg": ACCENT_DARK,
        "button_fg": "#FFFFFF",
        "progress_bg": "#3A3A3C",
        "border_color": "#3A3A3C",
        "corner_radius": CORNER_RADIUS,
    }
}

# Export the themes for the rest of the application to import.
__all__ = ["LIGHT_THEME", "DARK_THEME"]
