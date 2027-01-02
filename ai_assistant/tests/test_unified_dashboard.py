# nosec
"""Smoke tests for the unified tabbed dashboard.

These verify the dashboard constructs cleanly, exposes the ``chat`` attribute
that ``gui/app.py`` relies on, wires the telemetry receiver, and can switch
between every tab without errors.
"""

import customtkinter as ctk

from ai_assistant.gui.view.unified_dashboard import UnifiedDashboard


def test_unified_dashboard_builds_and_switches_tabs():
    root = ctk.CTk()
    try:
        dash = UnifiedDashboard(root)
        dash.pack(fill="both", expand=True)
        root.update()

        # app.py relies on main_win.dashboard.chat
        assert dash.chat is not None
        assert hasattr(dash.chat, "submit_message")

        # The analytics page is the registered telemetry receiver.
        assert dash._chat._sidebar is dash._pages["analytics"]

        # Every page exists and can be shown without errors.
        for key, _label in dash.TABS:
            assert key in dash._pages
            dash._show_tab(key)
            root.update()
    finally:
        root.destroy()


def test_unified_dashboard_telemetry_labels_update():
    root = ctk.CTk()
    try:
        dash = UnifiedDashboard(root)
        dash.pack(fill="both", expand=True)
        root.update()
        analytics = dash._pages["analytics"]
        analytics.update_telemetry(3, 120, 42, avg_response=1.5, error_count=0)
        root.update()
        assert analytics.session_msg_label.cget("text") == "3"
        assert analytics.session_char_label.cget("text") == "120"
        assert analytics.session_time_label.cget("text") == "42s"
        assert analytics.avg_response_label.cget("text") == "1.5s"
        assert analytics.error_count_label.cget("text") == "0"
    finally:
        root.destroy()