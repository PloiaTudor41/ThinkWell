# nosec
"""Tests for the color‑scheme / gradient customization system."""

from ai_assistant.gui.theme_schemes import SCHEMES, ThemeStore, theme_store

_FIELDS = (
    "accent",
    "accent_hover",
    "accent_soft",
    "accent_soft_dark",
    "accent_text_dark",
    "grad_light_top",
    "grad_light_bottom",
    "grad_dark_top",
    "grad_dark_bottom",
)


def _is_hex(value: str) -> bool:
    if not isinstance(value, str) or len(value) != 7 or not value.startswith("#"):
        return False
    try:
        int(value[1:], 16)
    except ValueError:
        return False
    return True


def test_schemes_have_valid_colors():
    assert len(SCHEMES) >= 4
    for key, scheme in SCHEMES.items():
        assert scheme.key == key
        assert scheme.label
        for field in _FIELDS:
            assert _is_hex(getattr(scheme, field)), f"{key}.{field} is not a hex color"


def test_scheme_palette_dict_maps_theme_keys():
    palette = theme_store.current().palette_dict()
    scheme = theme_store.current()
    assert palette["accent_light"] == scheme.accent
    assert palette["accent_dark"] == scheme.accent
    assert palette["light_bg"] == scheme.grad_light_top
    assert palette["light_bg_bottom"] == scheme.grad_light_bottom
    assert palette["dark_bg"] == scheme.grad_dark_top
    assert palette["dark_bg_bottom"] == scheme.grad_dark_bottom
    assert palette["secondary_accent"] == scheme.accent_soft
    assert palette["secondary_accent_dark"] == scheme.accent_soft_dark


def test_theme_manager_uses_active_scheme():
    from ai_assistant.gui import theme_manager

    palette = theme_manager._load_palette()
    scheme = theme_store.current()
    assert palette["accent_light"] == scheme.accent
    assert palette["dark_bg"] == scheme.grad_dark_top


def test_theme_store_singleton_current_and_apply():
    assert ThemeStore() is theme_store
    original = theme_store.scheme_key
    other = next(k for k in SCHEMES if k != original)
    received = []
    theme_store.register_listener(lambda scheme: received.append(scheme.key))
    try:
        assert theme_store.apply(original) is False  # same key → no‑op
        assert theme_store.apply("nope") is False    # unknown key → no‑op
        assert theme_store.apply(other) is True
        assert theme_store.scheme_key == other
        assert theme_store.current().key == other
        assert received and received[-1] == other
    finally:
        theme_store.apply(original, notify=False)


def test_theme_store_persistence_roundtrip():
    original = theme_store.scheme_key
    other = next(k for k in SCHEMES if k != original)
    try:
        theme_store.apply(original, notify=False)
        theme_store.apply(other, notify=False)
        # The store keeps one shared SettingsService, so the write is visible.
        assert theme_store._get_settings_service().get("color_scheme") == other
    finally:
        theme_store.apply(original, notify=False)


def test_dashboard_rebuilds_pages_on_scheme_change():
    import customtkinter as ctk

    from ai_assistant.gui.view import unified_dashboard as ud

    root = ctk.CTk()
    try:
        dash = ud.UnifiedDashboard(root)
        dash.pack(fill="both", expand=True)
        root.update()

        original = ud.theme_store.scheme_key
        other = next(k for k in ud.SCHEMES if k != original)
        old_pages = dict(dash._pages)
        old_chat = dash._pages["chat"].chat_panel

        try:
            ud.theme_store.apply(other, notify=True)
            root.update()

            # The chat page (history included) and pomodoro survive the swap…
            assert dash._pages["chat"] is old_pages["chat"]
            assert dash._pages["pomodoro"] is old_pages["pomodoro"]
            assert dash._pages["chat"].chat_panel is old_chat
            # …while the scheme‑dependent pages are recreated.
            for key in ("tasks", "reminders", "notes", "analytics", "settings"):
                assert dash._pages[key] is not old_pages[key]

            # Telemetry receiver and chat wiring were re‑established.
            assert dash._chat._sidebar is dash._pages["analytics"]
            assert dash._pages["settings"]._chat is old_chat

            # Module palette globals follow the active scheme.
            assert ud.ACCENT == ud.theme_store.current().accent
        finally:
            ud.theme_store.apply(original, notify=False)
            ud._refresh_palette()
            root.update()
    finally:
        root.destroy()