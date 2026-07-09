# nosec
# Tests for AIClient (dummy implementation)

import asyncio
import pytest
from ai_assistant.ai.ai_client import AIClient

@pytest.mark.asyncio
async def test_dummy_chat_returns_placeholder():
    client = AIClient()
    response = await client.chat([{"role": "user", "content": "Hello"}])
    assert isinstance(response, str)  # nosec
    assert "Dummy AI response" in response  # nosec

def test_chat_sync_wrapper():
    client = AIClient()
    response = client.chat_sync([{"role": "user", "content": "Hi"}])
    assert "Dummy AI response" in response  # nosec
