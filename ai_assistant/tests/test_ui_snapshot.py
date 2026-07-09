"""UI snapshot test for ThinkWell.

Captures a screenshot of either the full window, sidebar or chat panel and
compares its SHA256 hash against a stored baseline. Baselines are kept under
`tests/baselines/` as `<component>.sha256`. If a baseline is missing the test
writes the hash and fails, prompting the developer to verify the change.

Dependencies: Pillow (PIL) for image handling.
"""

import threading
import time
import hashlib
import pathlib
import sys
from PIL import ImageGrab

def _run_app():
    # Ensure repo root on path.
    repo_root = pathlib.Path(__file__).resolve().parents[2]
    if str(repo_root) not in sys.path:
        sys.path.insert(0, str(repo_root))
    from ai_assistant.gui.controller.main_controller import MainController
    import customtkinter as ctk
    root = ctk.CTk()
    controller = MainController(root)
    view = controller.get_view()
    global _app_root, _view
    _app_root = root
    _view = view
    root.mainloop()

def _capture(component: str):
    """Capture screenshot for the given component and return (Image, hash)."""
    time.sleep(2)  # allow UI to render
    img = ImageGrab.grab()
    if component == "sidebar":
        widget = _view.sidebar
    elif component == "chat_panel":
        widget = _view.chat
    else:
        return img, hashlib.sha256(img.tobytes()).hexdigest()
    # Crop to widget bounds.
    x = widget.winfo_rootx()
    y = widget.winfo_rooty()
    w = widget.winfo_width()
    h = widget.winfo_height()
    cropped = img.crop((x, y, x + w, y + h))
    return cropped, hashlib.sha256(cropped.tobytes()).hexdigest()

def test_ui_snapshot(tmp_path, component="full"):
    thread = threading.Thread(target=_run_app, daemon=True)
    thread.start()
    img, img_hash = _capture(component)

    baseline_dir = pathlib.Path(__file__).parent / "baselines"
    baseline_dir.mkdir(exist_ok=True)
    baseline_file = baseline_dir / f"{component}.sha256"

    if not baseline_file.exists():
        baseline_file.write_text(img_hash)
        img.save(baseline_dir / f"{component}.png")
        assert False, f"Baseline for {component} created – re‑run test to validate."
    else:
        expected = baseline_file.read_text().strip()
        assert img_hash == expected, f"{component} UI snapshot differs from baseline."

    # Cleanup
    try:
        from ai_assistant.gui.app import root as _root
        _root.quit()
    except Exception:
        pass
    thread.join(timeout=2)
