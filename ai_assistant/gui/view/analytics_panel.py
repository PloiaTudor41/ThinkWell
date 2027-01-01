import customtkinter as ctk
from datetime import datetime, timezone
from ai_assistant.services.telemetry_service import get_daily_stats

class AnalyticsPanel(ctk.CTkToplevel):
    """Simple analytics window showing daily usage stats.

    Shows the total number of messages, characters typed and an estimated token
    cost for the current day. The data is read from the persistent JSON file
    managed by ``TelemetryService``.
    """

    def __init__(self, master: ctk.CTk, *args, **kwargs):
        super().__init__(master, *args, **kwargs)
        self.title("Analytics Dashboard")
        self.geometry("300x200")
        self.resizable(False, False)
        self._build_ui()
        self._refresh()

    def _build_ui(self):
        self.msg_label = ctk.CTkLabel(self, text="Messages: 0")
        self.msg_label.pack(fill="x", padx=20, pady=5)
        self.char_label = ctk.CTkLabel(self, text="Characters: 0")
        self.char_label.pack(fill="x", padx=20, pady=5)
        self.cost_label = ctk.CTkLabel(self, text="Estimated cost: $0.00")
        self.cost_label.pack(fill="x", padx=20, pady=5)
        self.refresh_btn = ctk.CTkButton(self, text="Refresh", command=self._refresh)
        self.refresh_btn.pack(fill="x", padx=20, pady=10)

    def _refresh(self):
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        stats = get_daily_stats(today)
        msgs = stats.get("messages", 0)
        chars = stats.get("chars", 0)
        # Very rough token estimate: 1 token ≈ 4 characters.
        tokens = chars / 4
        # Use token pricing from config (default fallback if missing).
        try:
            from ai_assistant.config import TOKEN_PRICING, ANTHROPIC_MODEL
            # Assume current model is stored in settings (fallback to Anthropic).
            from ai_assistant.services.settings_service import SettingsService
            from ai_assistant.database.database import Database
            settings = SettingsService(Database())
            model = settings.get("selected_model", ANTHROPIC_MODEL)
            price_per_1k = TOKEN_PRICING.get(model, 0.0)
            cost = (tokens / 1000) * price_per_1k
        except Exception:
            cost = 0.0
        self.msg_label.configure(text=f"Messages: {msgs}")
        self.char_label.configure(text=f"Characters: {chars}")
        self.cost_label.configure(text=f"Estimated cost: ${cost:.4f}")
