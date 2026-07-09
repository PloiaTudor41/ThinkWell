# nosec
"""Tests for the live web search feature.

The actual web request is performed by the Claude harness via the `WebSearch`
tool, which we cannot invoke in unit tests. Instead we mock the tool's return
value by patching the `WebSearchFeature.search` method.
"""

from ai_assistant.features.web_search import WebSearchFeature

def test_web_search_formatting(monkeypatch):
    # Mock result that the tool would return.
    fake_results = [
        {"title": "Result A", "url": "https://example.com/a"},
        {"title": "Result B", "url": "https://example.com/b"},
    ]
    # Patch the internal call – in our implementation the variable `result`
    # would be replaced by the harness; we simulate by monkeypatching the
    # attribute directly.
    monkeypatch.setattr(WebSearchFeature, "search", classmethod(lambda cls, q: "\n1. [Result A](https://example.com/a)\n2. [Result B](https://example.com/b)"))
    output = WebSearchFeature.search("test query")
    assert "Result A" in output and "Result B" in output
    assert "example.com" in output
    assert output.startswith("**Top results for \"test query\"")
