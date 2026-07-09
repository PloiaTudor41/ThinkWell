"""Theme colour definitions for the CustomTkinter UI.

Deeper neutrals and indigo accents with explicit gradient stop colours for
backgrounds, cards, and buttons.
"""

# ---------------------------------------------------------------------------
# Light mode
# ---------------------------------------------------------------------------
LIGHT_BG_TOP = "#F0F0F5"
LIGHT_BG_BOTTOM = "#D8D8DE"
LIGHT_BG = LIGHT_BG_TOP
LIGHT_SURFACE = "#FAFAFE"
LIGHT_SURFACE_BOTTOM = "#ECECF2"
LIGHT_TEXT = "#1D1D1F"
LIGHT_TEXT_MUTED = "#7C7C80"
LIGHT_PRIMARY = "#4A48C9"
LIGHT_PRIMARY_DEEP = "#3A38A8"
LIGHT_PRIMARY_HOVER = "#5553D6"
LIGHT_SECONDARY = "#9B49C8"
LIGHT_ACCENT = "#2FBF5A"
LIGHT_LINES = "#C8C8CE"

# ---------------------------------------------------------------------------
# Dark mode
# ---------------------------------------------------------------------------
DARK_BG_TOP = "#141416"
DARK_BG_BOTTOM = "#060608"
DARK_BG = DARK_BG_TOP
DARK_SURFACE = "#1A1A1D"
DARK_SURFACE_BOTTOM = "#121214"
DARK_SURFACE_ELEVATED = "#242428"
DARK_SURFACE_ELEVATED_BOTTOM = "#1A1A1E"
DARK_TEXT = "#F5F5F7"
DARK_TEXT_MUTED = "#8E8E93"
DARK_PRIMARY = "#5B59D6"
DARK_PRIMARY_DEEP = "#4543B8"
DARK_PRIMARY_HOVER = "#6E6CE8"
DARK_SECONDARY = "#A855C7"
DARK_ACCENT = "#28B84C"
DARK_LINES = "#3A3A3E"
DARK_PROGRESS_BG = "#2A2A2E"

CORNER_RADIUS = 10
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
        "button_fg": "#FFFFFF",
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
    "DARK_SURFACE_ELEVATED",
    "DARK_SURFACE_ELEVATED_BOTTOM",
    "DARK_TEXT",
    "DARK_TEXT_MUTED",
    "DARK_PRIMARY",
    "DARK_PRIMARY_DEEP",
    "DARK_PRIMARY_HOVER",
    "DARK_SECONDARY",
    "DARK_ACCENT",
    "DARK_LINES",
    "DARK_PROGRESS_BG",
    "CORNER_RADIUS",
    "BUTTON_CORNER_RADIUS",
]
