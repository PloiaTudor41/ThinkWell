"""Colour helpers for gradients and darker UI shades."""

from __future__ import annotations


def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    value = hex_color.lstrip("#")
    if len(value) == 3:
        value = "".join(ch * 2 for ch in value)
    return int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16)


def _rgb_to_hex(red: int, green: int, blue: int) -> str:
    return f"#{red:02X}{green:02X}{blue:02X}"


def mix_hex(color_a: str, color_b: str, ratio: float) -> str:
    """Blend two hex colours. ``ratio`` 0 = ``color_a``, 1 = ``color_b``."""
    ratio = max(0.0, min(1.0, ratio))
    ar, ag, ab = _hex_to_rgb(color_a)
    br, bg, bb = _hex_to_rgb(color_b)
    return _rgb_to_hex(
        int(ar + (br - ar) * ratio),
        int(ag + (bg - ag) * ratio),
        int(ab + (bb - ab) * ratio),
    )


def darken(hex_color: str, amount: float = 0.12) -> str:
    return mix_hex(hex_color, "#000000", amount)


def lighten(hex_color: str, amount: float = 0.12) -> str:
    return mix_hex(hex_color, "#FFFFFF", amount)


def vertical_gradient_corners(
    light_top: str,
    light_bottom: str,
    dark_top: str,
    dark_bottom: str,
) -> list:
    """Four-corner tuple for CustomTkinter ``background_corner_colors``."""
    return [
        [light_top, dark_top],
        [light_top, dark_top],
        [light_bottom, dark_bottom],
        [light_bottom, dark_bottom],
    ]


def button_gradient_corners(
    light_base: str,
    light_deep: str,
    dark_base: str,
    dark_deep: str,
) -> list:
    """Slightly lighter top, deeper bottom – button depth."""
    return vertical_gradient_corners(
        lighten(light_base, 0.08),
        light_deep,
        lighten(dark_base, 0.06),
        dark_deep,
    )


def surface_gradient_corners(
    light_top: str,
    light_bottom: str,
    dark_top: str,
    dark_bottom: str,
) -> list:
    """Subtle card / panel depth."""
    return vertical_gradient_corners(light_top, light_bottom, dark_top, dark_bottom)
