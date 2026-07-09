#!/usr/bin/env python3
"""Generate UI snapshot baselines for ThinkWell.

This script launches the application, captures screenshots of the full window and
specific components (sidebar, chat panel, pomodoro window) and stores a SHA256
hash for each in `ai_assistant/tests/baselines/`.  It is intended to be run
locally after intentional UI changes to update the baseline hashes.

Usage:
    python scripts/generate_snapshot.py
"""

import pathlib
import time
import hashlib
import sys

# Pillow for image capture and cropping.
from PIL import ImageGrab

# Ensure the repository root is on sys.path.
repo_root = pathlib.Path(__file__).resolve().parents[2]
if str(repo_root) not in sys.path:
    sys.path.insert(0, str(repo_root))

# Import CustomTkinter and the MVC controller.
import customtkinter as ctk
from ai_assistant.gui.controller.main_controller import MainController

def _hash_image(img) -> str:
    """Return SHA256 hash of raw image bytes."""
    return hashlib.sha256(img.tobytes()).hexdigest()

def _capture_full(root) -> tuple[bytes, pathlib.Path]:
    """Capture the full screen after the UI is rendered and return image + path."""
    time.sleep(2)  # give UI time to appear
    img = ImageGrab.grab()
    return img, pathlib.Path("full_window.png")

def _capture_component(root, widget, name: str) -> tuple[bytes, pathlib.Path]:
    """Capture a screenshot of a specific widget.
    The widget must already be placed (pack/grid). The function computes the
    widget's screen coordinates, crops the full screenshot, and returns the image.
    """
    # Ensure geometry is up‑to‑date.
    root.update_idletasks()
    x = widget.winfo_rootx()
    y = widget.winfo_rooty()
    w = widget.winfo_width()
    h = widget.winfo_height()
    full = ImageGrab.grab()
    cropped = full.crop((x, y, x + w, y + h))
    return cropped, pathlib.Path(f"{name}.png")

def main():
    # Create the root window and MVC controller.
    root = ctk.CTk()
    controller = MainController(root)
    view = controller.get_view()

    # Capture full window.
    full_img, full_path = _capture_full(root)
    full_hash = _hash_image(full_img)
    # Capture sidebar and chat panel if they exist.
    sidebar_img, sidebar_path = _capture_component(root, view.sidebar, "sidebar")
    sidebar_hash = _hash_image(sidebar_img)
    chat_img, chat_path = _capture_component(root, view.chat, "chat_panel")
    chat_hash = _hash_image(chat_img)

    # Save images for manual inspection (optional).
    out_dir = pathlib.Path(__file__).resolve().parents[1] / "ai_assistant" / "tests" / "baselines"
    out_dir.mkdir(parents=True, exist_ok=True)
    for img, path in [(full_img, full_path), (sidebar_img, sidebar_path), (chat_img, chat_path)]:
        img.save(out_dir / path.name)

    # Write hashes.
    (out_dir / "full.sha256").write_text(full_hash)
    (out_dir / "sidebar.sha256").write_text(sidebar_hash)
    (out_dir / "chat_panel.sha256").write_text(chat_hash)
    print("Baseline snapshots generated:")
    print(f"  full:     {full_hash}")
    print(f"  sidebar:  {sidebar_hash}")
    print(f"  chat:     {chat_hash}")

    # Close the UI.
    root.destroy()

if __name__ == "__main__":
    main()
