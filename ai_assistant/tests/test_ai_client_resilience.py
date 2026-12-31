# nosec
"""Tests for AIClient resilience: retries, cache, error handling, contents."""

import pytest

from ai_assistant.ai import ai_client as ai_client_mod
from ai_assistant.ai.ai_client import AIClient


@pytest.fixture()
def gemini_client(monkeypatch):
    """An AIClient configured for Gemini with a fake SDK backend."""
    monkeypatch.setenv("GEMINI_API_KEY", "test_key")
    monkeypatch.delenv("GEMINI_MODEL", raising=False)
    client = AIClient(model="test-model")
    client._sdk = "genai"
    client._client = object()  # fake SDK client – _generate_sync is stubbed
    return client


def test_provider_and_model(gemini_client):
    assert gemini_client.provider == "gemini"
    assert gemini_client.model == "test-model"


def test_retry_then_success(gemini_client, monkeypatch):
    calls = {"n": 0}

    def flaky(contents, system_instruction):
        calls["n"] += 1
        if calls["n"] < 3:
            raise RuntimeError("503 UNAVAILABLE – backend temporarily down")
        return "recovered!"

    monkeypatch.setattr(gemini_client, "_generate_sync", flaky)
    monkeypatch.setattr(ai_client_mod.time, "sleep", lambda _s: None)

    result = gemini_client.chat_sync([{"role": "user", "content": "hi"}])
    assert result == "recovered!"
    assert calls["n"] == 3


def test_no_retry_on_permanent_error(gemini_client, monkeypatch):
    calls = {"n": 0}

    def bad_key(contents, system_instruction):
        calls["n"] += 1
        raise RuntimeError("400 API key not valid. Please pass a valid API key.")

    monkeypatch.setattr(gemini_client, "_generate_sync", bad_key)
    monkeypatch.setattr(ai_client_mod.time, "sleep", lambda _s: None)

    result = gemini_client.chat_sync([{"role": "user", "content": "hi"}])
    assert calls["n"] == 1  # permanent errors are not retried
    assert result.startswith("[Gemini Error:")
    assert "API key" in result


def test_retry_exhausted_returns_error(gemini_client, monkeypatch):
    def always_fails(contents, system_instruction):
        raise RuntimeError("429 RESOURCE_EXHAUSTED: quota exceeded")

    monkeypatch.setattr(gemini_client, "_generate_sync", always_fails)
    monkeypatch.setattr(ai_client_mod.time, "sleep", lambda _s: None)

    result = gemini_client.chat_sync([{"role": "user", "content": "hi"}])
    assert result.startswith("[Gemini Error:")
    assert "quota" in result.lower()


def test_cache_returns_same_result_without_second_call(gemini_client, monkeypatch):
    calls = {"n": 0}

    def counted(contents, system_instruction):
        calls["n"] += 1
        return "same"

    monkeypatch.setattr(gemini_client, "_generate_sync", counted)

    msgs = [{"role": "user", "content": "hello"}]
    first = gemini_client.chat_sync(msgs)
    second = gemini_client.chat_sync(msgs)
    assert first == second == "same"
    assert calls["n"] == 1  # second call served from cache


def test_cache_is_bounded(gemini_client, monkeypatch):
    monkeypatch.setattr(
        gemini_client, "_generate_sync", lambda c, s: "ok"
    )
    gemini_client._cache_size = 2
    gemini_client._response_cache.clear()
    for i in range(5):
        gemini_client.chat_sync([{"role": "user", "content": f"msg {i}"}])
    assert len(gemini_client._response_cache) == 2


def test_errors_are_not_cached(gemini_client, monkeypatch):
    state = {"fails": 1}

    def fails_then_works(contents, system_instruction):
        if state["fails"] > 0:
            state["fails"] -= 1
            raise RuntimeError("503 UNAVAILABLE")
        return "ok now"

    # Disable retries so the first chat() call surfaces the error instead of
    # recovering within the same call.
    gemini_client._max_retries = 0
    monkeypatch.setattr(gemini_client, "_generate_sync", fails_then_works)

    msgs = [{"role": "user", "content": "hi"}]
    first = gemini_client.chat_sync(msgs)
    assert first.startswith("[Gemini Error:")
    second = gemini_client.chat_sync(msgs)  # error not cached – real retry
    assert second == "ok now"


def test_build_contents_roles_and_merging(gemini_client):
    messages = [
        {"role": "user", "content": "one"},
        {"role": "assistant", "content": "two"},
        {"role": "assistant", "content": "three"},
        {"role": "user", "content": ""},  # empty – skipped
    ]
    contents = gemini_client._build_contents(messages)
    assert [c.role for c in contents] == ["user", "model"]
    # The two assistant messages were merged into one Content with two parts.
    assert len(contents[1].parts) == 2


def test_empty_messages_returns_empty(gemini_client):
    assert gemini_client.chat_sync([]) == ""


def test_dummy_provider_unchanged(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    client = AIClient()
    assert client.provider == "dummy"
    assert client.chat_sync([{"role": "user", "content": "hi"}]) == "[Dummy AI response]"


# ----------------------------------------------------------------------
# Streaming (stream_chat_sync)
# ----------------------------------------------------------------------

def test_stream_emits_accumulated_chunks(gemini_client, monkeypatch):
    def fake_stream(messages, system_instruction):
        yield "Hello"
        yield " world"
        yield "!"

    monkeypatch.setattr(gemini_client, "_iter_stream", fake_stream)

    seen = []
    result = gemini_client.stream_chat_sync(
        [{"role": "user", "content": "hi"}], on_chunk=seen.append
    )
    assert result == "Hello world!"
    # on_chunk receives the accumulated text each time.
    assert seen == ["Hello", "Hello world", "Hello world!"]


def test_stream_falls_back_to_retry_on_early_failure(gemini_client, monkeypatch):
    def broken_stream(messages, system_instruction):
        raise RuntimeError("503 UNAVAILABLE high demand")
        yield  # pragma: no cover – makes this a generator function

    monkeypatch.setattr(gemini_client, "_iter_stream", broken_stream)
    monkeypatch.setattr(
        gemini_client, "_generate_sync", lambda payload, si: "recovered via retry"
    )
    monkeypatch.setattr(ai_client_mod.time, "sleep", lambda _s: None)

    seen = []
    result = gemini_client.stream_chat_sync(
        [{"role": "user", "content": "hi"}], on_chunk=seen.append
    )
    assert result == "recovered via retry"
    assert seen == ["recovered via retry"]


def test_stream_mid_failure_keeps_partial(gemini_client, monkeypatch):
    def half_stream(messages, system_instruction):
        yield "partial answer"
        raise RuntimeError("500 INTERNAL error")

    monkeypatch.setattr(gemini_client, "_iter_stream", half_stream)

    result = gemini_client.stream_chat_sync([{"role": "user", "content": "hi"}])
    assert result.startswith("partial answer")
    assert "[Gemini Error:" in result
    # Mid-stream results must not be cached.
    assert len(gemini_client._response_cache) == 0


def test_stream_result_is_cached(gemini_client, monkeypatch):
    calls = {"n": 0}

    def counting_stream(messages, system_instruction):
        calls["n"] += 1
        yield "cached reply"

    monkeypatch.setattr(gemini_client, "_iter_stream", counting_stream)

    msgs = [{"role": "user", "content": "hi"}]
    first = gemini_client.stream_chat_sync(msgs)
    second = gemini_client.stream_chat_sync(msgs)
    assert first == second == "cached reply"
    assert calls["n"] == 1  # second call served from cache


def test_stream_dummy_provider(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    client = AIClient()
    seen = []
    result = client.stream_chat_sync(
        [{"role": "user", "content": "hi"}], on_chunk=seen.append
    )
    assert result == "[Dummy AI response]"
    assert seen == ["[Dummy AI response]"]


def test_stream_empty_messages(gemini_client):
    assert gemini_client.stream_chat_sync([]) == ""
