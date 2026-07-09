import os
import json
import uuid
from datetime import datetime
from typing import List, Dict, Any

from ai_assistant.config import Config


class ReminderManager:
    """Simple reminder system.

    Reminders are persisted to ``data/reminders.json`` within the ``ai_assistant``
    package directory. Each reminder has a unique ``id`` (UUID4), a ``message``
    string and a ``remind_at`` ISO‑8601 timestamp.

    The manager provides basic CRUD operations and a ``due_reminders`` helper
    that returns reminders whose time has passed. The UI can poll this method
    periodically (e.g., via ``app_launcher``) to display notifications.
    """

    _FILE_NAME = "reminders.json"

    def __init__(self) -> None:
        self._storage_path = os.path.join(Config.BASE_DIR, "data", self._FILE_NAME)
        os.makedirs(os.path.dirname(self._storage_path), exist_ok=True)
        self._reminders: List[Dict[str, Any]] = self._load()

    # ---------------------------------------------------------------------
    # Persistence helpers
    # ---------------------------------------------------------------------
    def _load(self) -> List[Dict[str, Any]]:
        """Load reminders from disk, returning an empty list on failure."""
        try:
            if os.path.exists(self._storage_path):
                with open(self._storage_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if isinstance(data, list):
                        return data
        except Exception:
            # Corrupted file – start fresh.
            pass
        return []

    def _save(self) -> None:
        """Write the current reminder list to ``reminders.json``."""
        try:
            with open(self._storage_path, "w", encoding="utf-8") as f:
                json.dump(self._reminders, f, ensure_ascii=False, indent=2)
        except Exception as exc:
            # In a real app we would log this; for now we re‑raise to make failures visible.
            raise exc

    # ---------------------------------------------------------------------
    # Public API
    # ---------------------------------------------------------------------
    def add_reminder(self, message: str, remind_at: datetime) -> str:
        """Create a new reminder.

        Parameters
        ----------
        message:
            Human‑readable reminder text.
        remind_at:
            When the reminder should fire (UTC assumed).

        Returns
        -------
        str
            The UUID of the newly created reminder.
        """
        reminder = {
            "id": str(uuid.uuid4()),
            "message": message,
            "remind_at": remind_at.isoformat(),
        }
        self._reminders.append(reminder)
        self._save()
        return reminder["id"]

    def remove_reminder(self, reminder_id: str) -> bool:
        """Delete a reminder by its ``id``.

        Returns ``True`` if a reminder was removed, ``False`` otherwise.
        """
        initial_len = len(self._reminders)
        self._reminders = [r for r in self._reminders if r["id"] != reminder_id]
        if len(self._reminders) != initial_len:
            self._save()
            return True
        return False

    def get_all(self) -> List[Dict[str, Any]]:
        """Return a shallow copy of all stored reminders."""
        return list(self._reminders)

    def due_reminders(self) -> List[Dict[str, Any]]:
        """Return reminders whose ``remind_at`` timestamp is in the past.

        The method does **not** delete the reminders; callers can decide whether
        to keep or purge them after handling.
        """
        now = datetime.utcnow()
        due = []
        for r in self._reminders:
            try:
                remind_time = datetime.fromisoformat(r["remind_at"])
                if remind_time <= now:
                    due.append(r)
            except Exception:
                # Skip malformed entries.
                continue
        return due

    # ---------------------------------------------------------------------
    # Convenience helpers used by the UI (optional)
    # ---------------------------------------------------------------------
    def format_reminder(self, reminder: Dict[str, Any]) -> str:
        """Return a human‑readable string for a reminder dict."""
        try:
            dt = datetime.fromisoformat(reminder["remind_at"]).strftime("%Y-%m-%d %H:%M:%S")
        except Exception:
            dt = reminder.get("remind_at", "unknown")
        return f"[{dt}] {reminder.get('message', '')} (id: {reminder.get('id', '')})"

# Export a singleton for easy import throughout the codebase.
reminder_manager = ReminderManager()
