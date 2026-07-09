"""ThemeSyncService – keep CustomTkinter appearance in sync with macOS system theme.

The service runs a daemon thread that polls ``darkdetect.isDark()`` every few seconds.
When the state changes it calls ``customtkinter.set_appearance_mode`` and persists the
choice via ``SettingsService``.

On non‑macOS platforms the class is a no‑op.
"""

import sys
import threading
import time

if sys.platform == "darwin":
    try:
        import darkdetect
    except ImportError:
        darkdetect = None  # The optional dependency will be installed on macOS.

    from ..services.settings_service import SettingsService
    from ..database.database import Database
    import customtkinter as ctk

    class ThemeSyncService:
        """Continuously monitor macOS appearance and update the UI.

        Parameters
        ----------
        poll_interval : float, optional
            Seconds between polls (default 2.0).
        """

        def __init__(self, poll_interval: float = 2.0):
            self.poll_interval = poll_interval
            self._stop_event = threading.Event()
            self._thread = threading.Thread(target=self._run, daemon=True)
            # Load persisted settings so we can write back when a change occurs.
            db = Database()
            self._settings = SettingsService(db)

        def start(self) -> None:
            """Start the background monitoring thread."""
            if not darkdetect:
                # Dependency not available – nothing to do.
                return
            self._thread.start()

        def stop(self) -> None:
            """Signal the thread to exit (called on shutdown)."""
            self._stop_event.set()
            self._thread.join(timeout=1.0)

        def _run(self) -> None:
            """Polling loop – checks system dark mode and updates UI if needed."""
            if not darkdetect:
                return
            last_state = darkdetect.isDark()
            while not self._stop_event.is_set():
                try:
                    current = darkdetect.isDark()
                    if current != last_state:
                        mode = "dark" if current else "light"
                        ctk.set_appearance_mode(mode)
                        # Persist for next launch.
                        self._settings.set("appearance_mode", mode)
                        last_state = current
                except Exception as exc:
                    # Never let an exception kill the thread – log and continue.
                    print(f"ThemeSyncService error: {exc}")
                time.sleep(self.poll_interval)
else:
    # Stub for non‑macOS platforms.
    class ThemeSyncService:
        def __init__(self, *args, **kwargs):
            pass
        def start(self):
            pass
        def stop(self):
            pass