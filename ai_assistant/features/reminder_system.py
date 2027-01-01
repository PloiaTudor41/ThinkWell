import os
import json
import uuid
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional
from collections import defaultdict
import time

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
        # Bidirectional indexes for task-reminder linking (reminder_id -> set of task_ids)
        self._reminder_task_index: Dict[str, Set[str]] = defaultdict(set)
        # Task to reminder index (task_id -> set of reminder_ids)
        self._task_reminder_index: Dict[str, Set[str]] = defaultdict(set)
        # Cache for performance optimization (TTL = 5 minutes)
        self._CACHE_TTL = 300  # 5 minutes in seconds
        self._reminder_cache: Dict[str, tuple] = {}  # reminder_id -> (timestamp, reminder_dict)
        self._task_cache: Dict[str, tuple] = {}  # task_id -> (timestamp, task_dict) - would need task manager
        self._linked_task_cache: Dict[str, tuple] = {}  # reminder_id -> (timestamp, task_dict or None)
        self._linked_reminders_cache: Dict[str, tuple] = {}  # task_id -> (timestamp, list of reminder_dicts)
        # Rebuild indexes to ensure consistency with loaded data
        self._rebuild_linking_indexes()

    def _rebuild_linking_indexes(self) -> None:
        """Rebuild the bidirectional indexes from current reminder data.
        This ensures index consistency after loading or bulk operations.
        """
        # Clear existing indexes
        self._reminder_task_index.clear()
        self._task_reminder_index.clear()

        # Build indexes from current reminders
        for reminder in self._reminders:
            reminder_id = reminder.get("id")
            linked_task_id = reminder.get("linked_task_id")

            if reminder_id and linked_task_id:
                # Add to bidirectional indexes
                self._reminder_task_index[reminder_id].add(linked_task_id)
                self._task_reminder_index[linked_task_id].add(reminder_id)

    # ---------------------------------------------------------------------
    # Caching helpers
    # ---------------------------------------------------------------------
    def _get_from_cache(self, cache: Dict[str, tuple], key: str) -> Any:
        """Get item from cache if it exists and is not expired."""
        if key in cache:
            timestamp, value = cache[key]
            if time.time() - timestamp < self._CACHE_TTL:
                return value
            else:
                # Remove expired entry
                del cache[key]
        return None

    def _save_to_cache(self, cache: Dict[str, tuple], key: str, value: Any) -> None:
        """Save item to cache with current timestamp."""
        cache[key] = (time.time(), value)

    def _invalidate_cache(self, cache: Dict[str, tuple], key: str = None) -> None:
        """Invalidate cache entry or entire cache."""
        if key is None:
            cache.clear()
        elif key in cache:
            del cache[key]

    # ---------------------------------------------------------------------
    # Cached getters for performance optimization
    # ---------------------------------------------------------------------
    def get_reminder_by_id(self, reminder_id: str) -> Optional[Dict[str, Any]]:
        """Get a reminder by ID with caching.

        Parameters
        ----------
        reminder_id:
            The ID of the reminder to retrieve.

        Returns
        -------
        Optional[Dict[str, Any]]
            The reminder dict if found and not expired, None otherwise.
        """
        # Check cache first
        cached = self._get_from_cache(self._reminder_cache, reminder_id)
        if cached is not None:
            return cached

        # If not in cache, search in reminders list
        for reminder in self._reminders:
            if reminder["id"] == reminder_id:
                # Save to cache
                self._save_to_cache(self._reminder_cache, reminder_id, reminder)
                return reminder
        return None

    def get_task_for_reminder_cached(self, reminder_id: str) -> Optional[Dict[str, Any]]:
        """Get the task linked to a reminder with caching.

        Parameters
        ----------
        reminder_id:
            The ID of the reminder.

        Returns
        -------
        Optional[Dict[str, Any]]
            The linked task dict if found, None if not linked or reminder doesn't exist.
        """
        # Check cache first
        cached = self._get_from_cache(self._linked_task_cache, reminder_id)
        if cached is not None:
            return cached

        # Get linked task ID from index (O(1))
        linked_task_id = None
        task_ids = self._reminder_task_index.get(reminder_id)
        if task_ids:
            # Assuming single link per reminder (as per current implementation)
            linked_task_id = next(iter(task_ids)) if task_ids else None

        if linked_task_id:
            # Import task manager locally to avoid circular imports
            from .task_manager import TaskManager
            tm = TaskManager()
            task = tm.get_task_by_id(linked_task_id)
            # Save to cache
            self._save_to_cache(self._linked_task_cache, reminder_id, task)
            return task
        return None

    def get_reminders_for_task_cached(self, task_id: str) -> List[Dict[str, Any]]:
        """Get all reminders linked to a task with caching.

        Parameters
        ----------
        task_id:
            The ID of the task.

        Returns
        -------
        List[Dict[str, Any]]
            List of reminder dicts linked to the task.
        """
        # Check cache first
        cached = self._get_from_cache(self._linked_reminders_cache, task_id)
        if cached is not None:
            return cached

        # Get reminder IDs from index (O(1))
        reminder_ids = self._task_reminder_index.get(task_id, set())
        reminders = []
        for rid in reminder_ids:
            reminder = self.get_reminder_by_id(rid)
            if reminder:
                reminders.append(reminder)

        # Save to cache
        self._save_to_cache(self._linked_reminders_cache, task_id, reminders)
        return reminders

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
                        # Ensure each reminder has a linked_task_id field
                        for reminder in data:
                            if "linked_task_id" not in reminder:
                                reminder["linked_task_id"] = None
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
    def add_reminder(self, message: str, remind_at: datetime, linked_task_id: Optional[str] = None) -> str:
        """Create a new reminder.

        Parameters
        ----------
        message:
            Human‑readable reminder text.
        remind_at:
            When the reminder should fire (UTC assumed).
        linked_task_id:
            Optional task ID to link this reminder to.

        Returns
        -------
        str
            The UUID of the newly created reminder.
        """
        reminder = {
            "id": str(uuid.uuid4()),
            "message": message,
            "remind_at": remind_at.isoformat(),
            "linked_task_id": linked_task_id,
        }
        self._reminders.append(reminder)

        # Update indexes if a task is linked
        if linked_task_id:
            self._reminder_task_index[reminder["id"]].add(linked_task_id)
            self._task_reminder_index[linked_task_id].add(reminder["id"])

        # Invalidate caches
        self._invalidate_cache(self._reminder_cache)
        self._invalidate_cache(self._linked_task_cache)
        if linked_task_id:
            self._invalidate_cache(self._linked_reminders_cache, linked_task_id)

        self._save()
        return reminder["id"]

    def remove_reminder(self, reminder_id: str) -> bool:
        """Delete a reminder by its ``id``.

        Returns ``True`` if a reminder was removed, ``False`` otherwise.
        """
        # Find the reminder to get its linked task for index cleanup
        reminder_to_remove = None
        for r in self._reminders:
            if r["id"] == reminder_id:
                reminder_to_remove = r
                break

        initial_len = len(self._reminders)
        self._reminders = [r for r in self._reminders if r["id"] != reminder_id]
        if len(self._reminders) != initial_len:
            # Clean up indexes
            if reminder_to_remove:
                linked_task_id = reminder_to_remove.get("linked_task_id")
                if linked_task_id:
                    self._reminder_task_index[reminder_id].discard(linked_task_id)
                    # Clean up empty sets to prevent memory leaks
                    if not self._reminder_task_index[reminder_id]:
                        del self._reminder_task_index[reminder_id]
                    self._task_reminder_index[linked_task_id].discard(reminder_id)
                    if not self._task_reminder_index[linked_task_id]:
                        del self._task_reminder_index[linked_task_id]

            # Invalidate caches
            self._invalidate_cache(self._reminder_cache, reminder_id)
            self._invalidate_cache(self._linked_task_cache, reminder_id)
            if reminder_to_remove:
                linked_task_id = reminder_to_remove.get("linked_task_id")
                if linked_task_id:
                    self._invalidate_cache(self._linked_reminders_cache, linked_task_id)

            self._save()
            return True
        return False

    def link_reminder_to_task(self, reminder_id: str, task_id: str) -> bool:
        """Link a reminder to a task.

        Parameters
        ----------
        reminder_id:
            The ID of the reminder to link.
        task_id:
            The ID of the task to link to.

        Returns
        -------
        bool
            True if the link was created, False if either item doesn't exist.
        """
        # Check if reminder exists
        reminder = None
        for r in self._reminders:
            if r["id"] == reminder_id:
                reminder = r
                break

        if not reminder:
            return False

        # Update the reminder's linked_task_id (assuming single link for now)
        reminder["linked_task_id"] = task_id

        # Update bidirectional indexes
        self._reminder_task_index[reminder_id].add(task_id)
        self._task_reminder_index[task_id].add(reminder_id)

        # Invalidate caches
        self._invalidate_cache(self._reminder_cache, reminder_id)
        self._invalidate_cache(self._linked_task_cache, reminder_id)
        self._invalidate_cache(self._linked_reminders_cache, task_id)

        self._save()
        return True

    def unlink_reminder_from_task(self, reminder_id: str) -> bool:
        """Remove the link between a reminder and its task.

        Parameters
        ----------
        reminder_id:
            The ID of the reminder to unlink.

        Returns
        -------
        bool
            True if the link was removed, False if reminder doesn't exist or wasn't linked.
        """
        reminder = None
        for r in self._reminders:
            if r["id"] == reminder_id:
                reminder = r
                break

        if not reminder:
            return False

        linked_task_id = reminder.get("linked_task_id")
        if not linked_task_id:
            return False  # Not linked

        # Remove from reminder
        reminder["linked_task_id"] = None

        # Update bidirectional indexes
        self._reminder_task_index[reminder_id].discard(linked_task_id)
        # Clean up empty sets
        if not self._reminder_task_index[reminder_id]:
            del self._reminder_task_index[reminder_id]
        self._task_reminder_index[linked_task_id].discard(reminder_id)
        if not self._task_reminder_index[linked_task_id]:
            del self._task_reminder_index[linked_task_id]

        self._save()
        return True

    def get_task_for_reminder(self, reminder_id: str) -> Optional[str]:
        """Get the task ID linked to a reminder.

        Parameters
        ----------
        reminder_id:
            The ID of the reminder.

        Returns
        -------
        Optional[str]
            The linked task ID, or None if not linked or reminder doesn't exist.
        """
        reminder = None
        for r in self._reminders:
            if r["id"] == reminder_id:
                reminder = r
                break

        if not reminder:
            return None

        return reminder.get("linked_task_id")

    def get_reminders_for_task(self, task_id: str) -> List[str]:
        """Get all reminder IDs linked to a task.

        Parameters
        ----------
        task_id:
            The ID of the task.

        Returns
        -------
        List[str]
            List of reminder IDs linked to the task.
        """
        return list(self._task_reminder_index.get(task_id, set()))

    def get_all(self) -> List[Dict[str, Any]]:
        """Return a shallow copy of all stored reminders."""
        return list(self._reminders)

    def due_reminders(self) -> List[Dict[str, Any]]:
        """Return reminders whose ``remind_at`` timestamp is in the past.

        The method does **not** delete the reminders; callers can decide whether
        to keep or purge them after handling.
        """
        now = datetime.now(timezone.utc)
        due = []
        for r in self._reminders:
            try:
                remind_time = datetime.fromisoformat(r["remind_at"])
                if remind_time.tzinfo is None:
                    # Naive timestamps are stored in local time.
                    remind_time = remind_time.astimezone()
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
