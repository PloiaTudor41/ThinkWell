"""Minimal stub for the Database class used by SettingsService.

The real application would provide a SQLite (or other) implementation. For the
purposes of unit testing we only need the methods referenced in SettingsService:

* ``get_all_settings`` – returns a dict of stored settings.
* ``set_setting`` – stores a key/value pair.
* ``execute`` – used for resetting settings (no‑op here).
"""

class Database:
    def __init__(self):
        self._store = {}

    def get_all_settings(self):
        # Return a copy to mimic real behaviour.
        return dict(self._store)

    def set_setting(self, key, value):
        self._store[key] = value

    def execute(self, *args, **kwargs):
        # No‑op placeholder for any SQL execution.
        pass
