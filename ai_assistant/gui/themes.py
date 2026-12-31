"""Theme colour definitions for the CustomTkinter UI.

Black-and-white theme with inverted button colors:
- Light mode: Black buttons on white background
- Dark mode: White buttons on dark background
"""

# ---------------------------------------------------------------------------
# Light mode (white background, black text, black buttons)
# ---------------------------------------------------------------------------
LIGHT_BG_TOP = "#FFFFFF"
LIGHT_BG_BOTTOM = "#F8F8F8"
LIGHT_BG = LIGHT_BG_TOP
LIGHT_SURFACE = "#FFFFFF"
LIGHT_SURFACE_BOTTOM = "#F8F8F8"
LIGHT_TEXT = "#000000"
LIGHT_TEXT_MUTED = "#555555"
LIGHT_PRIMARY = "#000000"          # Black buttons
LIGHT_PRIMARY_DEEP = "#000000"
LIGHT_PRIMARY_HOVER = "#333333"
LIGHT_SECONDARY = "#A9A9A9"
LIGHT_ACCENT = "#808080"
LIGHT_LINES = "#E0E0E0"

# ---------------------------------------------------------------------------
# Dark mode (dark background, white text, white buttons)
# ---------------------------------------------------------------------------
DARK_BG_TOP = "#000000"
DARK_BG_BOTTOM = "#111111"
DARK_BG = DARK_BG_TOP
DARK_SURFACE = "#111111"
DARK_SURFACE_BOTTOM = "#0A0A0A"
DARK_TEXT = "#FFFFFF"
DARK_TEXT_MUTED = "#CCCCCC"
DARK_PRIMARY = "#FFFFFF"          # White buttons
DARK_PRIMARY_DEEP = "#F0F0F0"
DARK_PRIMARY_HOVER = "#DDDDDD"
DARK_SECONDARY = "#404040"
DARK_ACCENT = "#606060"
DARK_LINES = "#333333"
DARK_PROGRESS_BG = "#222222"
DARK_SURFACE_ELEVATED = "#1A1A1A"
DARK_SURFACE_ELEVATED_BOTTOM = "#151515"

CORNER_RADIUS = 8
BUTTON_CORNER_RADIUS = 8

LIGHT_THEME = {
    "color": {
        "theme": "light",
        "bg": LIGHT_BG,
        "fg": LIGHT_TEXT,
        "accent": LIGHT_PRIMARY,
        "secondary": LIGHT_SECONDARY,
        "highlight": LIGHT_ACCENT,
        "button_bg": LIGHT_PRIMARY,
        "button_fg": "#FFFFFF",
        "progress_bg": LIGHT_LINES,
        "progress_color": LIGHT_ACCENT,
        "border_color": LIGHT_LINES,
        "hover_color": LIGHT_PRIMARY_HOVER,
        "corner_radius": CORNER_RADIUS,
    }
}

DARK_THEME = {
    "color": {
        "theme": "dark",
        "bg": DARK_BG,
        "fg": DARK_TEXT,
        "accent": DARK_PRIMARY,
        "secondary": DARK_SECONDARY,
        "highlight": DARK_ACCENT,
        "button_bg": DARK_PRIMARY,
        "button_fg": "#000000",
        "secondary_accent": DARK_ACCENT,
        "progress_bg": DARK_PROGRESS_BG,
        "progress_color": DARK_ACCENT,
        "border_color": DARK_LINES,
        "hover_color": DARK_PRIMARY_HOVER,
        "corner_radius": CORNER_RADIUS,
    }
}

__all__ = [
    "LIGHT_THEME",
    "DARK_THEME",
    "LIGHT_BG",
    "LIGHT_BG_TOP",
    "LIGHT_BG_BOTTOM",
    "LIGHT_SURFACE",
    "LIGHT_SURFACE_BOTTOM",
    "LIGHT_TEXT",
    "LIGHT_TEXT_MUTED",
    "LIGHT_PRIMARY",
    "LIGHT_PRIMARY_DEEP",
    "LIGHT_PRIMARY_HOVER",
    "LIGHT_SECONDARY",
    "LIGHT_ACCENT",
    "LIGHT_LINES",
    "DARK_BG",
    "DARK_BG_TOP",
    "DARK_BG_BOTTOM",
    "DARK_SURFACE",
    "DARK_SURFACE_BOTTOM",
    "DARK_TEXT",
    "DARK_TEXT_MUTED",
    "DARK_PRIMARY",
    "DARK_PRIMARY_DEEP",
    "DARK_PRIMARY_HOVER",
    "DARK_SECONDARY",
    "DARK_ACCENT",
    "DARK_LINES",
    "DARK_PROGRESS_BG",
    "DARK_SURFACE_ELEVATED",
    "DARK_SURFACE_ELEVATED_BOTTOM",
    "CORNER_RADIUS",
    "BUTTON_CORNER_RADIUS",
]