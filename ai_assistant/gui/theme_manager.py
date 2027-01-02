"""Theme manager for ThinkWell UI.

Builds a single unified CustomTkinter theme where every colour array is
``[light_mode, dark_mode]``.  Toggling appearance only switches the active
index – widgets update instantly without reloading a separate theme file.
"""

import copy
import json
import pathlib
import customtkinter as ctk

from .themes import (
    BUTTON_CORNER_RADIUS,
    CORNER_RADIUS,
    DARK_ACCENT,
    DARK_BG,
    DARK_BG_BOTTOM,
    DARK_LINES,
    DARK_PRIMARY,
    DARK_PRIMARY_DEEP,
    DARK_PRIMARY_HOVER,
    DARK_PROGRESS_BG,
    DARK_SECONDARY,
    DARK_SURFACE,
    DARK_SURFACE_BOTTOM,
    DARK_SURFACE_ELEVATED,
    DARK_SURFACE_ELEVATED_BOTTOM,
    DARK_TEXT,
    DARK_TEXT_MUTED,
    LIGHT_ACCENT,
    LIGHT_BG,
    LIGHT_BG_BOTTOM,
    LIGHT_LINES,
    LIGHT_PRIMARY,
    LIGHT_PRIMARY_DEEP,
    LIGHT_PRIMARY_HOVER,
    LIGHT_SECONDARY,
    LIGHT_SURFACE,
    LIGHT_SURFACE_BOTTOM,
    LIGHT_TEXT,
    LIGHT_TEXT_MUTED,
)
from .gradient_styles import apply_gradient_styles

_GUI_DIR = pathlib.Path(__file__).parent
_PALETTE_PATH = _GUI_DIR / "resources" / "palette.json"
_UNIFIED_THEME_PATH = _GUI_DIR / "thinkwell_theme.json"
_THEME_LOADED = False
_GRADIENT_ROOT = None
_MODE_LISTENERS: list = []


def register_gradient_root(widget) -> None:
    """Register the main container so gradients refresh on theme changes."""
    global _GRADIENT_ROOT
    _GRADIENT_ROOT = widget


def register_mode_listener(callback) -> None:
    """Register a callback invoked with the mode after ``apply_theme``.

    Used by widgets that repaint scheme-dependent gradients (backdrop,
    dashboard accent strip) whenever the appearance mode changes.
    """
    _MODE_LISTENERS.append(callback)


def _load_palette() -> dict:
    # The active color scheme (user-selectable combination) wins over the
    # optional palette.json override, which in turn wins over built-in themes.
    try:
        from .theme_schemes import theme_store

        return theme_store.current().palette_dict()
    except Exception:
        pass
    if _PALETTE_PATH.is_file():
        try:
            with open(_PALETTE_PATH, encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print(f"Failed to read palette file {_PALETTE_PATH}: {e}")
    return {}


def _load_base_theme() -> dict:
    base_path = pathlib.Path(ctk.__file__).parent / "assets" / "themes" / "blue.json"
    with open(base_path, encoding="utf-8") as f:
        return json.load(f)


def _mode_pair(light: str, dark: str) -> list:
    """CustomTkinter colour slot: index 0 = light, index 1 = dark."""
    return [light, dark]


def _complete_theme(partial: dict) -> dict:
    theme = copy.deepcopy(_load_base_theme())
    for section, values in partial.items():
        if section == "color":
            continue
        if section not in theme:
            theme[section] = values
        elif isinstance(values, dict):
            theme[section].update(values)
    return theme


def _build_unified_theme(palette=None) -> dict:
    """Build one theme file with distinct light and dark palettes."""
    palette = palette or _load_palette()

    l_bg = palette.get("light_bg", LIGHT_BG)
    l_bg_bottom = palette.get("light_bg_bottom", LIGHT_BG_BOTTOM)
    l_primary = palette.get("accent_light", LIGHT_PRIMARY)
    l_primary_deep = palette.get("accent_light_deep", LIGHT_PRIMARY_DEEP)
    l_secondary = palette.get("secondary_light", LIGHT_SECONDARY)
    l_highlight = palette.get("highlight_light", palette.get("secondary_accent", LIGHT_ACCENT))
    l_text = palette.get("text_light", LIGHT_TEXT)
    l_lines = palette.get("lines_light", LIGHT_LINES)
    l_surface = palette.get("light_surface", LIGHT_SURFACE)
    l_surface_bottom = palette.get("light_surface_bottom", LIGHT_SURFACE_BOTTOM)

    d_bg = palette.get("dark_bg", DARK_BG)
    d_bg_bottom = palette.get("dark_bg_bottom", DARK_BG_BOTTOM)
    d_primary = palette.get("accent_dark", DARK_PRIMARY)
    d_primary_deep = palette.get("accent_dark_deep", DARK_PRIMARY_DEEP)
    d_secondary = palette.get("secondary_dark", DARK_SECONDARY)
    d_highlight = palette.get("highlight_dark", palette.get("secondary_accent_dark", DARK_ACCENT))
    d_hover = palette.get("primary_hover_dark", DARK_PRIMARY_HOVER)
    d_text = DARK_TEXT
    d_lines = palette.get("lines_dark", DARK_LINES)
    d_surface = palette.get("dark_surface", DARK_SURFACE)
    d_surface_bottom = palette.get("dark_surface_bottom", DARK_SURFACE_BOTTOM)
    d_elevated = palette.get("dark_surface_elevated", DARK_SURFACE_ELEVATED)
    d_elevated_bottom = palette.get(
        "dark_surface_elevated_bottom", DARK_SURFACE_ELEVATED_BOTTOM
    )
    d_track = palette.get("dark_progress_bg", DARK_PROGRESS_BG)

    mp = _mode_pair
    r = CORNER_RADIUS
    br = BUTTON_CORNER_RADIUS

    return _complete_theme({
        "CTk": {"fg_color": mp(l_bg, d_bg)},
        "CTkToplevel": {"fg_color": mp(l_bg, d_bg)},
        "CTkFrame": {
            "corner_radius": r,
            "border_width": 0,
            "fg_color": mp(l_surface, d_elevated),
            "top_fg_color": mp(l_bg, d_bg),
            "border_color": mp(l_lines, d_lines),
        },
        "CTkButton": {
            "corner_radius": br,
            "border_width": 0,
            "fg_color": mp(l_primary, d_primary),
            "hover_color": mp(l_primary_deep, d_primary_deep),
            "border_color": mp(l_primary_deep, d_primary_deep),
            "text_color": mp("#FFFFFF", "#000000"),
        },
        "CTkLabel": {
            "fg_color": "transparent",
            "text_color": mp(l_text, d_text),
        },
        "CTkEntry": {
            "corner_radius": br,
            "border_width": 1,
            "fg_color": mp(l_surface, d_elevated_bottom),
            "border_color": mp(l_lines, d_lines),
            "text_color": mp(l_text, d_text),
            "placeholder_text_color": mp(LIGHT_TEXT_MUTED, DARK_TEXT_MUTED),
        },
        "CTkSlider": {
            "fg_color": mp(l_lines, d_track),
            "progress_color": mp(l_primary, d_primary),
            "button_color": mp(l_surface, d_text),
            "button_hover_color": mp(l_primary, d_hover),
        },
        "CTkCheckBox": {
            "corner_radius": br,
            "border_width": 2,
            "fg_color": mp(l_primary, d_primary),
            "border_color": mp(l_lines, d_lines),
            "hover_color": mp(LIGHT_PRIMARY_HOVER, d_hover),
            "checkmark_color": mp("#FFFFFF", "#FFFFFF"),
            "text_color": mp(l_text, d_text),
        },
        "CTkSwitch": {
            "fg_color": mp(l_lines, d_track),
            "progress_color": mp(l_highlight, d_highlight),
            "button_color": mp(l_surface, "#FFFFFF"),
            "text_color": mp(l_text, d_text),
        },
        "CTkRadioButton": {
            "fg_color": mp(l_primary, d_primary),
            "border_color": mp(l_lines, d_lines),
            "hover_color": mp(LIGHT_PRIMARY_HOVER, d_hover),
            "text_color": mp(l_text, d_text),
        },
        "CTkProgressBar": {
            "fg_color": mp(l_lines, d_track),
            "progress_color": mp(l_primary, d_primary),
        },
        "CTkOptionMenu": {
            "corner_radius": br,
            "fg_color": mp(l_primary, d_primary),
            "button_color": mp(l_primary_deep, d_primary_deep),
            "button_hover_color": mp(l_secondary, d_secondary),
            "text_color": mp("#FFFFFF", "#000000"),
        },
        "CTkComboBox": {
            "corner_radius": br,
            "border_width": 1,
            "fg_color": mp(l_surface, d_elevated_bottom),
            "border_color": mp(l_lines, d_lines),
            "button_color": mp(l_lines, d_lines),
            "button_hover_color": mp(l_primary, d_primary),
            "text_color": mp(l_text, d_text),
        },
        "CTkTextbox": {
            "corner_radius": br,
            "border_width": 1,
            "fg_color": mp(l_surface, d_elevated_bottom),
            "border_color": mp(l_lines, d_lines),
            "text_color": mp(l_text, d_text),
            "scrollbar_button_color": mp(l_lines, d_track),
            "scrollbar_button_hover_color": mp(LIGHT_TEXT_MUTED, d_lines),
        },
        "CTkScrollableFrame": {
            "label_fg_color": mp(l_bg_bottom, d_bg_bottom),
        },
        "DropdownMenu": {
            "fg_color": mp(l_surface, d_elevated),
            "hover_color": mp(l_surface_bottom, d_surface_bottom),
            "text_color": mp(l_text, d_text),
        },
        "CTkSegmentedButton": {
            "corner_radius": br,
            "border_width": 0,
            "fg_color": mp("#E8EAEE", d_track),
            "selected_color": mp(l_surface, d_elevated),
            "selected_hover_color": mp(l_surface_bottom, d_elevated_bottom),
            "unselected_color": mp("#E8EAEE", d_track),
            "unselected_hover_color": mp("#DCDFE5", d_surface),
            "text_color": mp(l_text, d_text),
        },
        "CTkScrollbar": {
            "fg_color": "transparent",
            "button_color": mp("#C7C7CC", d_track),
            "button_hover_color": mp(LIGHT_TEXT_MUTED, d_lines),
        },
    })


def _ensure_unified_theme_file() -> pathlib.Path:
    theme = _build_unified_theme()
    with open(_UNIFIED_THEME_PATH, "w", encoding="utf-8") as f:
        json.dump(theme, f, indent=2)
    return _UNIFIED_THEME_PATH


def _load_unified_theme_once() -> None:
    """Regenerate and load the unified theme on each apply."""
    global _THEME_LOADED
    path = _ensure_unified_theme_file()
    ctk.set_default_color_theme(str(path))
    _THEME_LOADED = True


def apply_theme(mode: str) -> None:
    """Apply appearance mode using the unified ThinkWell theme."""
    if mode not in ("light", "dark"):
        mode = "light"
    _load_unified_theme_once()
    ctk.set_appearance_mode(mode)
    if _GRADIENT_ROOT is not None:
        apply_gradient_styles(_GRADIENT_ROOT)
    for callback in list(_MODE_LISTENERS):
        try:
            callback(mode)
        except Exception as e:
            print(f"Appearance-mode listener failed: {e}")
    try:
        from ..services.settings_service import SettingsService
        from ..database.database import Database
        db = Database()
        settings = SettingsService(db)
        settings.set("appearance_mode", mode)
    except Exception as e:
        print(f"Failed to persist appearance mode: {e}")


def _apply_static_theme(mode: str) -> None:
    """Backward-compatible alias used by older code paths."""
    apply_theme(mode)


def _build_light_theme(palette=None, accent=None) -> dict:
    """Return the unified theme (light colours live at index 0)."""
    return _build_unified_theme(palette or {})


def _build_dark_theme(palette=None, accent=None) -> dict:
    """Return the unified theme (dark colours live at index 1)."""
    return _build_unified_theme(palette or {})


def get_current_palette() -> dict:
    try:
        mode = ctk.get_appearance_mode()
    except Exception:
        mode = "light"
    palette = _load_palette()
    is_dark = str(mode).lower() == "dark"
    return {
        "mode": "dark" if is_dark else "light",
        "accent": palette.get("accent_dark" if is_dark else "accent_light"),
        "background": palette.get("dark_bg" if is_dark else "light_bg"),
        "secondary_accent": palette.get(
            "secondary_accent_dark" if is_dark else "secondary_accent"
        ),
    }
