# nosec
# Tests for AIClient provider selection

import os
import pytest
from ai_assistant.ai.ai_client import AIClient

def test_dummy_provider_when_no_key(monkeypatch):
    # Ensure no provider keys are set
    monkeypatch.delenv("CLAUDE_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    client = AIClient()
    assert client.provider == "dummy"
    assert client.model == "dummy-model"

def test_gemini_provider_when_key_present(monkeypatch):
    # The client prioritizes Google Gemini; Anthropic detection was
    # intentionally removed to reduce latency. No network call is made here.
    monkeypatch.delenv("CLAUDE_API_KEY", raising=False)
    monkeypatch.setenv("GEMINI_API_KEY", "test_key")
    client = AIClient(model="test-model")
    assert client.provider == "gemini"
    assert client.model == "test-model"



