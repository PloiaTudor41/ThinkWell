"""
services/settings_service.py — Settings Service
Saves and loads user preferences to/from the database.
Acts as a bridge between config.py (defaults) and the database (user overrides).

Usage:
    from services.settings_service import SettingsService
    settings = SettingsService(db)
    settings.set("theme", "light")
    theme = settings.get("theme")           # "light"
    theme = settings.get("theme", "dark")   # falls back to "dark" if not set
"""

from typing import Any, Dict, Optional
from ai_assistant.database.database import Database
from ai_assistant.services.logger_service import get_logger

logger = get_logger(__name__)


class SettingsService:
    """
    Manages persistent user settings via the database.
    All values are stored as strings — use the typed helpers
    (get_bool, get_int) when you need a specific type.
    """

    def __init__(self, db: Database):
        self.db = db
        self._cache: Dict[str, str] = {}
        self._load_all()

    # ──────────────────────────────────────────
    # Core get / set
    # ──────────────────────────────────────────

    def _load_all(self) -> None:
        """Load all settings into memory cache on startup."""
        try:
            self._cache = self.db.get_all_settings()
        except Exception as e:
            logger.error(f"Failed to load settings: {e}")
            self._cache = {}

    def set(self, key: str, value: Any) -> None:
        """Save a setting. Value is converted to string automatically."""
        str_value = str(value)
        try:
            self.db.set_setting(key, str_value)
            self._cache[key] = str_value
            logger.debug(f"Setting saved: {key} = {str_value}")
        except Exception as e:
            logger.error(f"Failed to save setting '{key}': {e}")

    def get(self, key: str, default: str = "") -> str:
        """Get a setting as string. Returns default if not found."""
        return self._cache.get(key, default)

    # ──────────────────────────────────────────
    # Typed helpers
    # ──────────────────────────────────────────

    def get_bool(self, key: str, default: bool = False) -> bool:
        """Get a setting as boolean. Truthy values: 'true', '1', 'yes'."""
        val = self.get(key, str(default)).lower()
        return val in ("true", "1", "yes")

    def get_int(self, key: str, default: int = 0) -> int:
        """Get a setting as integer."""
        try:
            return int(self.get(key, str(default)))
        except ValueError:
            return default

    def get_float(self, key: str, default: float = 0.0) -> float:
        """Get a setting as float."""
        try:
            return float(self.get(key, str(default)))
        except ValueError:
            return default

    # ──────────────────────────────────────────
    # Convenience methods
    # ──────────────────────────────────────────

    def get_theme(self) -> str:
        from config import THEME
        return self.get("theme", THEME)

    def set_theme(self, theme: str) -> None:
        self.set("theme", theme)

    def get_ai_model(self) -> str:
        from config import ANTHROPIC_MODEL
        return self.get("ai_model", ANTHROPIC_MODEL)

    def set_ai_model(self, model: str) -> None:
        self.set("ai_model", model)

    def get_all(self) -> Dict[str, str]:
        """Return a copy of all settings."""
        return dict(self._cache)

    def reset_to_defaults(self) -> None:
        """Clear all saved settings (app will fall back to config.py defaults)."""
        try:
            self.db.execute("DELETE FROM settings")
            self._cache.clear()
            logger.info("Settings reset to defaults.")
        except Exception as e:
            logger.error(f"Failed to reset settings: {e}")