"""settings_model – thin wrapper around SettingsService for MVC separation.

Provides a clean API for the controller to read/write persisted settings without
importing the service directly. This makes the controller easier to unit‑test.
"""

from ai_assistant.services.settings_service import SettingsService
from ai_assistant.database.database import Database

class SettingsModel:
    def __init__(self):
        self._db = Database()
        self._service = SettingsService(self._db)

    # Appearance mode -----------------------------------------------------
    def get_appearance_mode(self) -> str:
        mode = self._service.get("appearance_mode")
        return mode if mode in ("light", "dark") else "light"

    def set_appearance_mode(self, mode: str) -> None:
        if mode not in ("light", "dark"):
            raise ValueError("Invalid appearance mode")
        self._service.set("appearance_mode", mode)

    # Selected model ------------------------------------------------------
    def get_selected_model(self) -> str | None:
        return self._service.get("selected_model")

    def set_selected_model(self, model_id: str) -> None:
        self._service.set("selected_model", model_id)

    # Accent colour -------------------------------------------------------
    def get_accent_color(self) -> str | None:
        return self._service.get("accent_color")

    def set_accent_color(self, colour: str) -> None:
        self._service.set("accent_color", colour)
