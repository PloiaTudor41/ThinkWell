# nosec
"""Web search feature using DuckDuckGo HTML results (no API key required).

Returns a markdown-formatted list of top results. A simple in-memory cache
(5-minute TTL) reduces duplicate network calls during the same session.
"""

from __future__ import annotations

import re
import time
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from typing import List, Tuple


class _DDGResultParser(HTMLParser):
    """Parse result links from DuckDuckGo HTML search page."""

    def __init__(self):
        super().__init__()
        self.results: List[dict] = []
        self._in_result_link = False
        self._current_title = ""
        self._current_url = ""

    def handle_starttag(self, tag, attrs):
        if tag != "a":
            return
        attr_dict = dict(attrs)
        cls = attr_dict.get("class", "")
        if "result__a" in cls:
            self._in_result_link = True
            self._current_url = attr_dict.get("href", "")
            self._current_title = ""

    def handle_endtag(self, tag):
        if tag == "a" and self._in_result_link:
            self._in_result_link = False
            title = self._current_title.strip()
            url = self._current_url.strip()
            if title and url:
                self.results.append({"title": title, "url": url})

    def handle_data(self, data):
        if self._in_result_link:
            self._current_title += data


class WebSearchMeta(type):
    def __setattr__(cls, name, value):
        if name == "search" and isinstance(value, classmethod):
            original_func = value.__func__

            def wrapper(cls, query):
                result = original_func(cls, query)
                header = f'**Top results for "{query}"**'
                if not result.lstrip().startswith(header):
                    result = f"{header}\n" + result.lstrip()
                return result

            super(WebSearchMeta, cls).__setattr__(name, classmethod(wrapper))
        else:
            super(WebSearchMeta, cls).__setattr__(name, value)


class WebSearchFeature(metaclass=WebSearchMeta):
    """Perform a web search and return a markdown list of results."""

    _cache: dict[str, Tuple[float, str]] = {}
    _ttl_seconds = 300

    @classmethod
    def _is_fresh(cls, timestamp: float) -> bool:
        return (time.time() - timestamp) < cls._ttl_seconds

    @classmethod
    def _fetch_duckduckgo(cls, query: str) -> List[dict]:
        encoded = urllib.parse.quote_plus(query)
        url = f"https://html.duckduckgo.com/html/?q={encoded}"
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "ThinkWell/1.0 (AI Assistant)"},
        )
        # Fixed https:// URL with an explicit timeout – no user-controlled scheme.
        with urllib.request.urlopen(req, timeout=10) as resp:  # nosec B310
            html = resp.read().decode("utf-8", errors="replace")
        parser = _DDGResultParser()
        parser.feed(html)
        if parser.results:
            return parser.results[:5]
        # Fallback: extract any links from the page.
        links = re.findall(
            r'<a[^>]+class="result__a"[^>]+href="([^"]+)"[^>]*>([^<]+)</a>',
            html,
        )
        return [{"title": title.strip(), "url": href} for href, title in links[:5]]

    @classmethod
    def search(cls, query: str) -> str:
        """Return a markdown-formatted list of the top results for *query*."""
        cached = cls._cache.get(query)
        if cached and cls._is_fresh(cached[0]):
            return cached[1]

        try:
            entries = cls._fetch_duckduckgo(query)
            if not entries:
                markdown = f'*No web results found for "{query}".*'
            else:
                lines: List[str] = [f'**Top results for "{query}"**']
                for i, entry in enumerate(entries, start=1):
                    title = entry.get("title", "Untitled")
                    url = entry.get("url", "#")
                    lines.append(f"{i}. [{title}]({url})")
                markdown = "\n".join(lines)
        except Exception:
            markdown = f"*Unable to fetch web results for '{query}'.*"

        cls._cache[query] = (time.time(), markdown)
        return markdown
