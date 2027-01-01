import os
from datetime import datetime, timedelta, timezone

from ..features.reminder_system import reminder_manager

def test_add_and_remove_reminder(tmp_path):
    # Use a temporary data directory to avoid polluting real data.
    # Monkey-patch the storage path for this test.
    original_path = reminder_manager._storage_path
    try:
        reminder_manager._storage_path = os.path.join(tmp_path, "reminders.json")
        # Ensure a clean state.
        reminder_manager._reminders = []
        reminder_manager._save()

        # Add a reminder 1 minute in the future.
        future = datetime.now(timezone.utc) + timedelta(minutes=1)
        rid = reminder_manager.add_reminder("Test reminder", future)
        assert isinstance(rid, str)
        assert len(reminder_manager.get_all()) == 1

        # Remove it.
        removed = reminder_manager.remove_reminder(rid)
        assert removed is True
        assert reminder_manager.get_all() == []
    finally:
        # Restore original path.
        reminder_manager._storage_path = original_path
        # Reload original reminders from disk.
        reminder_manager._reminders = reminder_manager._load()
