# nosec
# Placeholder unit tests for memory_manager

import pytest
from ai_assistant.ai.memory_manager import load_history, add_message

def test_load_history_returns_list():
    hist = load_history()
    assert isinstance(hist, list)  # nosec

def test_add_message_appends():
    # Use a fresh list to avoid side‑effects
    # Ensure we start with a clean memory file
    from ai_assistant.ai.memory_manager import MEMORY_FILE
    open(MEMORY_FILE, 'w').close()
    add_message({"role":"user","content":"test"})
    hist = load_history()
    assert hist and hist[-1]["content"] == "test"  # nosec
