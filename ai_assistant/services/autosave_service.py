#!/usr/bin/env python3
"""AutosaveService – periodically persists the chat conversation to disk.

The service is instantiated by ``ChatPanel`` and keeps a debounced timer that
writes the current ``history`` list to ``ai_assistant/data/conversation.json``
every ``interval`` seconds (default 30 s).  The write is performed in a separate
thread to avoid blocking the UI.
"""

import json
import threading
import pathlib
import time

class AutosaveService:
    def __init__(self, history_getter, interval: int = 30):
        """Create a new autosave service.

        Parameters
        ----------
        history_getter : callable
            Function returning the current conversation history list.
        interval : int, optional
            Seconds between saves (default 30).
        """
        self._history_getter = history_getter
        self.interval = interval
        self._stop_event = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def _run(self):
        while not self._stop_event.wait(self.interval):
            try:
                history = self._history_getter()
                data_path = pathlib.Path(__file__).resolve().parents[3] / "ai_assistant" / "data" / "conversation.json"
                data_path.parent.mkdir(parents=True, exist_ok=True)
                data_path.write_text(json.dumps(history, indent=2), encoding="utf-8")
            except Exception as e:
                # The autosave should never crash the app.
                print(f"[Autosave] failed: {e}")

    def stop(self):
        self._stop_event.set()
        self._thread.join(timeout=1)
