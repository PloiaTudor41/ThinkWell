# nosec
# Tests for AIClient provider selection

import os
import pytest
from ai_assistant.ai.ai_client import AIClient

def test_dummy_provider_when_no_key(monkeypatch):
    # Ensure CLAUDE_API_KEY is not set
    monkeypatch.delenv("CLAUDE_API_KEY", raising=False)
    client = AIClient()
    assert client.provider == "dummy"
    assert client.model == "dummy-model"

def test_anthropic_provider_when_key_present(monkeypatch):
    # Set a dummy key – the client will initialize Anthropics but we won't make a network call
    monkeypatch.setenv("CLAUDE_API_KEY", "test_key")
    client = AIClient(model="test-model")
    assert client.provider == "anthropic"
    assert client.model == "test-model"
    # The _client attribute should be an instance of Anthropics client
    assert hasattr(client, "_client")
    # Do not actually call the API in this test – just ensure the object exists



