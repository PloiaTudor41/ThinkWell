"""Simple JSON‑backed memory manager.

Stores recent conversation turns in ``data/memory.json``.  The manager
provides two operations used by ``ChatPanel``:
- ``add_message`` – append a role/content dict to the persistent file.
- ``load_history`` – read the file and return the stored list, defaulting to an
  empty list if the file does not exist.

The implementation is deliberately lightweight – it does not attempt any
locking or concurrency guarantees because the UI runs in a single process.
"""

import json
import os
from pathlib import Path
from typing import List, Dict

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)
MEMORY_FILE = DATA_DIR / "memory.json"


def _ensure_file():
    if not MEMORY_FILE.exists():
        MEMORY_FILE.write_text(json.dumps([]))


def load_history() -> List[Dict[str, str]]:
    """Return the persisted conversation history.

    If the JSON file is missing or corrupted, an empty list is returned.
    """
    _ensure_file()
    try:
        with open(MEMORY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []


def add_message(message: Dict[str, str]):
    """Append a single ``{"role": ..., "content": ...}`` entry to memory.
    """
    _ensure_file()
    history = load_history()
    history.append(message)
    with open(MEMORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, indent=2)
