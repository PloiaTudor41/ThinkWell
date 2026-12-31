"""Utility to extract a colour palette from reference images.

The function downloads each image URL (or local file path), extracts the dominant colours using the
`colorthief` library (fallback to Pillow if unavailable), merges the palettes
and writes a JSON file ``resources/palette.json`` that the theme manager can
read.
"""

import json
import os
import pathlib
import sys
import tempfile
from typing import List, Dict

# Optional dependencies – try to import; fall back if missing.
try:
    from colorthief import ColorThief
except Exception:  # pragma: no cover
    ColorThief = None
    from PIL import Image
    import urllib.request

# ``requests`` gives us an easy way to set a User‑Agent header, but it may not be
# installed in every environment. If it is missing we fall back to ``urllib``.
try:
    import requests
except Exception:  # pragma: no cover
    requests = None

# Path where the generated palette will be stored (relative to this file).
_PALETTE_PATH = pathlib.Path(__file__).parent / "resources" / "palette.json"

def _download_image(url: str) -> bytes:
    """Download an image (or read a local file) and return its raw bytes.

    * If ``url`` is a path that exists on disk, read it directly – this lets the
      user bypass network restrictions.
    * Otherwise perform an HTTP GET with a friendly ``User‑Agent`` header so
      hosts that block generic scripts (like Google image CDN) will serve the
      image.
    """
    # 1️⃣  Local‑file shortcut
    local_path = pathlib.Path(url)
    if local_path.is_file():
        return local_path.read_bytes()

    # 2️⃣  HTTP download – try ``requests`` first because it handles redirects
    #     and headers cleanly.
    if requests is not None:
        try:
            resp = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=15)
            resp.raise_for_status()
            return resp.content
        except Exception as e:
            # Fall back to ``urllib`` if anything goes wrong.
            print(f"requests failed for {url}: {e}", file=sys.stderr)

    # 3️⃣  urllib fallback – we also set a User‑Agent header here.
    # Only allow http/https schemes so file:// or custom schemes can never be
    # fetched through this path.
    if not url.lower().startswith(("http://", "https://")):
        raise ValueError(f"Only http/https URLs are supported, got: {url!r}")
    try:
        req = urllib.request.Request(
            url, headers={"User-Agent": "Mozilla/5.0"}
        )
        # Scheme is validated above (http/https only) – B310 is a false
        # positive here.
        with urllib.request.urlopen(req, timeout=15) as f:  # nosec B310
            return f.read()
    except Exception as e:
        raise RuntimeError(f"Failed to download image {url}: {e}")

def _extract_colors(image_bytes: bytes) -> List[tuple]:
    """Return a list of RGB tuples representing the dominant colours.

    * If ``colorthief`` is available we ask it for the top 5 colours.
    * Otherwise we use Pillow to quantise the image to a small palette and
      return the most frequent colours.
    """
    if ColorThief:
        # ``ColorThief`` works with a file‑like object.
        from io import BytesIO
        with BytesIO(image_bytes) as f:
            thief = ColorThief(f)
            return thief.get_palette(color_count=5)
    else:
        # Pillow fallback – resize to speed up processing.
        img = Image.open(BytesIO(image_bytes)).convert("RGB").resize((100, 100))
        colors = img.getcolors(maxcolors=1000) or []
        # Sort by frequency (most common first) and keep the top 5.
        colors.sort(key=lambda c: c[0], reverse=True)
        return [c[1] for c in colors[:5]]

def _rgb_to_hex(rgb: tuple) -> str:
    """Convert an ``(R, G, B)`` tuple to a ``#RRGGBB`` hex string."""
    return f"#{rgb[0]:02x}{rgb[1]:02x}{rgb[2]:02x}"

def extract_palette_from_urls(urls: List[str]) -> Dict[str, str]:
    """Download each URL (or read a local file), extract a small colour palette
    and return a merged dictionary.

    The returned dictionary contains the keys expected by ``theme_manager``:
        - ``light_bg``
        - ``dark_bg``
        - ``accent_light``
        - ``accent_dark``
        - ``secondary_accent``
    All values are ``#RRGGBB`` strings.
    """
    merged: List[tuple] = []
    for url in urls:
        try:
            data = _download_image(url)
            merged.extend(_extract_colors(data))
        except Exception as e:
            print(f"Failed to process {url}: {e}", file=sys.stderr)
            continue

    # If we have no colours (all downloads failed), fall back to a safe palette.
    if not merged:
        merged = [
            (33, 150, 243),   # blue
            (255, 193, 7),    # amber
            (76, 175, 80),    # green
            (244, 67, 54),    # red
            (156, 39, 176),   # purple
        ]

    # Simple heuristic: first colour = primary accent, second = secondary accent,
    # last two = background colours (light then dark).
    accent_light = _rgb_to_hex(merged[0])
    secondary_accent = _rgb_to_hex(merged[1])
    light_bg = _rgb_to_hex(merged[-2])
    dark_bg = _rgb_to_hex(merged[-1])
    accent_dark = accent_light  # keep same accent for dark mode (can be tweaked later)

    return {
        "light_bg": light_bg,
        "dark_bg": dark_bg,
        "accent_light": accent_light,
        "accent_dark": accent_dark,
        "secondary_accent": secondary_accent,
    }

def write_palette(palette: Dict[str, str], path: pathlib.Path = _PALETTE_PATH) -> None:
    """Write the palette dictionary to ``path`` as pretty‑printed JSON.
    The directory is created if it does not already exist.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(palette, f, indent=2)
    print(f"Palette written to {path}")

if __name__ == "__main__":  # pragma: no cover
    if len(sys.argv) < 2:
        print("Usage: palette_extractor <url1> [<url2> ...]")
        sys.exit(1)
    urls = sys.argv[1:]
    palette = extract_palette_from_urls(urls)
    write_palette(palette)
