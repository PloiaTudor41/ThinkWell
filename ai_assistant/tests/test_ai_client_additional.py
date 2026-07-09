# nosec
# Additional tests for AIClient (dummy implementation)

import pytest
from ai_assistant.ai.ai_client import AIClient

def test_default_model_is_dummy():
    client = AIClient()
    assert client.model == "dummy-model"  # nosec

def test_custom_model_assignment():
    client = AIClient(model="custom-model")
    assert client.model == "custom-model"  # nosec

def test_chat_sync_returns_placeholder():
    client = AIClient()
    # The sync wrapper should return the same placeholder string as the async method
    sync_response = client.chat_sync([{"role":"user", "content":"test"}])
    assert sync_response == "[Dummy AI response]"  # nosec
