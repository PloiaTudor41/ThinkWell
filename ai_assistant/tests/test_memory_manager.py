# Placeholder unit tests for memory_manager

import pytest
from ai_assistant.ai.memory_manager import load_history, add_message

def test_load_history_returns_list():
    hist = load_history()
    assert isinstance(hist, list)

def test_add_message_appends():
    # Use a fresh list to avoid side‑effects
    from ai_assistant.ai.memory_manager import _memory_file_path
    # Ensure the memory file is empty for the test
    open(_memory_file_path, 'w').close()
    add_message({"role":"user","content":"test"})
    hist = load_history()
    assert hist and hist[-1]["content"] == "test"
