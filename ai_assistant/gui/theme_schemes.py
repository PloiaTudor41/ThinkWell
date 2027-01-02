"""Color schemes ("color combinations") and gradient stops for ThinkWell.

A :class:`Scheme` bundles an accent colour with matching gradient stops and
soft tints so every surface of the app can share one coherent palette. The
active scheme is held by the :data:`theme_store` singleton, persisted through
``SettingsService`` (key ``color_scheme``) and broadcast to listeners (the
unified dashboard, the gradient backdrop, …) whenever the user picks a new
combination in Settings.

The scheme also produces the palette dictionary consumed by
``theme_manager._load_palette`` so the CustomTkinter global theme (buttons,
entries, dropdowns used by widgets that don't override their colours) follows
the chosen combination too.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Dict, List, Optional


@dataclass(frozen=True)
class Scheme:
    """One coherent color combination: accent + gradient stops + soft tints."""

    key: str
    label: str
    accent: str            # primary accent (light mode)
    accent_hover: str      # darker accent for hover / pressed states
    accent_soft: str       # light-mode tinted surface (soft buttons, pills)
    accent_soft_dark: str  # dark-mode tinted surface
    accent_text_dark: str  # accent text colour on dark tinted surfaces
    grad_light_top: str    # page backdrop gradient, light mode
    grad_light_bottom: str
    grad_dark_top: str     # page backdrop gradient, dark mode
    grad_dark_bottom: str

    def palette_dict(self) -> Dict[str, str]:
        """Palette mapping consumed by ``theme_manager._load_palette``."""
        return {
            "accent_light": self.accent,
            "accent_light_deep": self.accent_hover,
            "secondary_accent": self.accent_soft,
            "secondary_light": self.accent_soft,
            "secondary_accent_dark": self.accent_soft_dark,
            "secondary_dark": self.accent_soft_dark,
            "highlight_light": self.accent,
            "light_bg": self.grad_light_top,
            "light_bg_bottom": self.grad_light_bottom,
            "accent_dark": self.accent,
            "accent_dark_deep": self.accent_hover,
            "highlight_dark": self.accent,
            "primary_hover_dark": self.accent_hover,
            "dark_bg": self.grad_dark_top,
            "dark_bg_bottom": self.grad_dark_bottom,
        }


SCHEMES: Dict[str, Scheme] = {
    "indigo": Scheme(
        key="indigo",
        label="Indigo",
        accent="#4F6EF7",
        accent_hover="#3D5BE0",
        accent_soft="#E7EDFE",
        accent_soft_dark="#2C3757",
        accent_text_dark="#93A9FF",
        grad_light_top="#FBFCFF",
        grad_light_bottom="#EDF1FB",
        grad_dark_top="#0B0E1A",
        grad_dark_bottom="#151B30",
    ),
    "ocean": Scheme(
        key="ocean",
        label="Ocean",
        accent="#0E9AA7",
        accent_hover="#0B7C86",
        accent_soft="#DFF5F6",
        accent_soft_dark="#123A3D",
        accent_text_dark="#6FD3DC",
        grad_light_top="#F7FCFC",
        grad_light_bottom="#E8F6F6",
        grad_dark_top="#061214",
        grad_dark_bottom="#0E2226",
    ),
    "sunset": Scheme(
        key="sunset",
        label="Sunset",
        accent="#E85D4A",
        accent_hover="#C94A39",
        accent_soft="#FDE8E4",
        accent_soft_dark="#3D2320",
        accent_text_dark="#FF9C8A",
        grad_light_top="#FFFBF9",
        grad_light_bottom="#FBEDE9",
        grad_dark_top="#140B09",
        grad_dark_bottom="#261512",
    ),
    "forest": Scheme(
        key="forest",
        label="Forest",
        accent="#3E8E5A",
        accent_hover="#2F7047",
        accent_soft="#E4F3E9",
        accent_soft_dark="#16301F",
        accent_text_dark="#7FC99A",
        grad_light_top="#FAFDFB",
        grad_light_bottom="#ECF6EF",
        grad_dark_top="#0A140E",
        grad_dark_bottom="#14251B",
    ),
    "rose": Scheme(
        key="rose",
        label="Rose",
        accent="#D65A8E",
        accent_hover="#B54473",
        accent_soft="#FAE5EF",
        accent_soft_dark="#3A1F2C",
        accent_text_dark="#F49AC0",
        grad_light_top="#FFFAFC",
        grad_light_bottom="#F9EBF1",
        grad_dark_top="#140A10",
        grad_dark_bottom="#261420",
    ),
    "graphite": Scheme(
        key="graphite",
        label="Graphite",
        accent="#5A6472",
        accent_hover="#454E5A",
        accent_soft="#ECEEF1",
        accent_soft_dark="#262B33",
        accent_text_dark="#AEB6C2",
        grad_light_top="#FBFBFC",
        grad_light_bottom="#EEF0F2",
        grad_dark_top="#0C0D10",
        grad_dark_bottom="#171A1F",
    ),
}

SCHEME_DEFAULT = "indigo"
SCHEME_ORDER: List[str] = list(SCHEMES.keys())


class ThemeStore:
    """Holds the active color scheme and broadcasts changes to listeners."""

    _instance: Optional["ThemeStore"] = None

    def __new__(cls) -> "ThemeStore":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._listeners: List[Callable[[Scheme], None]] = []
            cls._instance._scheme_key = SCHEME_DEFAULT
            cls._instance._loaded = False
            cls._instance._settings = None
        return cls._instance

    # -- persistence ---------------------------------------------------------
    def _get_settings_service(self):
        """Lazily created, shared SettingsService (survives across calls)."""
        if self._settings is None:
            from ai_assistant.database.database import Database
            from ai_assistant.services.settings_service import SettingsService

            self._settings = SettingsService(Database())
        return self._settings

    def _load_persisted(self) -> None:
        if self._loaded:
            return
        self._loaded = True
        try:
            key = self._get_settings_service().get("color_scheme")
            if key in SCHEMES:
                self._scheme_key = key
        except Exception as exc:
            print(f"Failed to load persisted color scheme: {exc}")

    def _persist(self) -> None:
        try:
            self._get_settings_service().set("color_scheme", self._scheme_key)
        except Exception as exc:
            print(f"Failed to persist color scheme: {exc}")

    # -- public API ---------------------------------------------------------
    @property
    def scheme_key(self) -> str:
        self._load_persisted()
        return self._scheme_key

    def current(self) -> Scheme:
        """The active :class:`Scheme` (falls back to the default)."""
        self._load_persisted()
        return SCHEMES.get(self._scheme_key, SCHEMES[SCHEME_DEFAULT])

    def apply(self, key: str, notify: bool = True) -> bool:
        """Switch to scheme *key*; returns ``True`` when something changed.

        With ``notify=False`` the change is applied silently – useful when the
        caller needs to run further steps (e.g. regenerating the CustomTkinter
        theme) before listeners rebuild their widgets.
        """
        if key not in SCHEMES:
            return False
        self._load_persisted()
        if key == self._scheme_key:
            return False
        self._scheme_key = key
        self._persist()
        if notify:
            self.notify()
        return True

    def notify(self) -> None:
        scheme = self.current()
        for callback in list(self._listeners):
            try:
                callback(scheme)
            except Exception as exc:
                print(f"Theme scheme listener failed: {exc}")

    def register_listener(self, callback: Callable[[Scheme], None]) -> None:
        self._listeners.append(callback)


# Process-wide singleton used across the GUI layer.
theme_store = ThemeStore()