import json
import pathlib
from datetime import datetime, timezone

# Simple JSON‑based telemetry persistence (one file per day).
_TELEMETRY_FILE = pathlib.Path(__file__).resolve().parents[2] / "data" / "telemetry.json"

def _load_data() -> dict:
    if _TELEMETRY_FILE.is_file():
        try:
            with _TELEMETRY_FILE.open("r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}

def _save_data(data: dict) -> None:
    _TELEMETRY_FILE.parent.mkdir(parents=True, exist_ok=True)
    with _TELEMETRY_FILE.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

def record(messages: int, chars: int) -> None:
    """Add the given counts to today’s telemetry entry.

    The JSON structure is ``{"YYYY-MM-DD": {"messages": int, "chars": int}}``.
    """
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    data = _load_data()
    entry = data.get(today, {"messages": 0, "chars": 0})
    entry["messages"] += messages
    entry["chars"] += chars
    data[today] = entry
    _save_data(data)

def get_daily_stats(date_str: str | None = None) -> dict:
    """Return telemetry for the given ISO date (default: today)."""
    if date_str is None:
        date_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    data = _load_data()
    return data.get(date_str, {"messages": 0, "chars": 0})
