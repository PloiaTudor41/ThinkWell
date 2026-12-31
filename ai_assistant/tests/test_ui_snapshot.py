"""UI snapshot test for ThinkWell.

Captures a screenshot of either the full window, sidebar or chat panel and
compares its SHA256 hash against a stored baseline. Baselines are kept under
`tests/baselines/` as `<component>.sha256`. If a baseline is missing the test
writes the hash and fails, prompting the developer to verify the change.

The UI is created and torn down on the *main* thread: Tk must not be run from
a background thread, and leaving a live mainloop behind corrupts the Tcl
interpreter for any later test in the same pytest process.

Dependencies: Pillow (PIL) for image handling.
"""

import hashlib
import pathlib
import sys
import time

from PIL import ImageGrab


def _capture_widget(img, widget):
    """Crop ``img`` to the widget's on-screen bounds."""
    x = widget.winfo_rootx()
    y = widget.winfo_rooty()
    w = widget.winfo_width()
    h = widget.winfo_height()
    return img.crop((x, y, x + w, y + h))


def test_ui_snapshot(tmp_path, component="full"):
    # Ensure repo root on path.
    repo_root = pathlib.Path(__file__).resolve().parents[2]
    if str(repo_root) not in sys.path:
        sys.path.insert(0, str(repo_root))

    from ai_assistant.gui.controller.main_controller import MainController
    import customtkinter as ctk

    # Build the UI on the main thread and pump the event loop briefly so the
    # window renders, without ever entering a (never-returning) mainloop.
    root = ctk.CTk()
    try:
        controller = MainController(root)
        view = controller.get_view()
        root.update_idletasks()
        for _ in range(10):
            root.update()
            time.sleep(0.2)

        img = ImageGrab.grab()
        if component == "sidebar":
            target = _capture_widget(img, view.sidebar)
        elif component == "chat_panel":
            target = _capture_widget(img, view.chat)
        else:
            target = img
        img_hash = hashlib.sha256(target.tobytes()).hexdigest()
    finally:
        root.destroy()

    baseline_dir = pathlib.Path(__file__).parent / "baselines"
    baseline_dir.mkdir(exist_ok=True)
    baseline_file = baseline_dir / f"{component}.sha256"

    if not baseline_file.exists():
        baseline_file.write_text(img_hash)
        target.save(baseline_dir / f"{component}.png")
        raise AssertionError(
            f"Baseline for {component} created – re-run test to validate."
        )

    expected = baseline_file.read_text().strip()
    assert img_hash == expected, f"{component} UI snapshot differs from baseline."
