"""AI client for ThinkWell.

Provider strategy
-----------------
1. Google Gemini (``GEMINI_API_KEY``) – the primary provider, using the
   modern ``google-genai`` SDK (with a fallback to the deprecated
   ``google-generativeai`` package if the new one is not installed).
2. Dummy provider – static placeholder used when no API key is configured
   (e.g. during tests or first run).

Reliability features
--------------------
- Automatic retries with exponential backoff + jitter for transient errors
  (rate limits, 5xx, network hiccups).
- Request timeout so a hung connection never freezes the UI thread.
- Bounded in-memory response cache (identical prompts answered instantly).
- Friendly, actionable error messages surfaced as ``[Gemini Error: ...]``.
"""

import asyncio
import json
import logging
import os
import random
import time
from collections import OrderedDict
from pathlib import Path

# Load environment variables from .env if present (for local development).
# Skip loading .env when running under pytest (PYTEST_CURRENT_TEST is set) so
# test‑specific environment does not leak into production logic.
if not os.getenv("PYTEST_CURRENT_TEST"):
    env_path = Path(__file__).resolve().parents[2] / ".env"
    if env_path.is_file():
        try:
            from dotenv import load_dotenv
            load_dotenv(dotenv_path=env_path)
        except Exception:
            # python-dotenv is optional – users can set env vars manually.
            pass

logger = logging.getLogger(__name__)

# Substrings that mark a failure as transient (worth retrying).
_RETRYABLE_MARKERS = (
    "429", "500", "503", "resource_exhausted", "unavailable",
    "deadline_exceeded", "internal", "timeout", "timed out",
    "connection", "temporar", "rate limit", "try again",
)

# Substrings that mark a permanent failure (retrying is pointless).
_PERMANENT_MARKERS = (
    "api key not valid", "api_key_invalid", "permission_denied",
    "permission denied", "not found", "invalid argument", "400",
)


class AIClient:
    """Resilient AI client focused on Google Gemini."""

    def __init__(
        self,
        model: str | None = None,
        *,
        max_retries: int = 3,
        timeout_s: float = 60.0,
        cache_size: int = 64,
        max_output_tokens: int = 2048,
    ):
        # ────────────────────────────────────────────────
        # Provider detection:
        #   1. Google Gemini (GEMINI_API_KEY)
        #   2. Dummy fallback (if no Gemini key)
        # ────────────────────────────────────────────────
        self._max_retries = max(0, int(max_retries))
        self._timeout_s = float(timeout_s)
        self._max_output_tokens = int(max_output_tokens)
        self._response_cache: "OrderedDict[str, str]" = OrderedDict()
        self._cache_size = max(1, int(cache_size))

        gemini_key = os.getenv("GEMINI_API_KEY")
        if gemini_key:
            self.provider = "gemini"
            self.model = (
                model
                or os.getenv("GEMINI_MODEL")
                or "gemini-2.5-flash"
            )
            self._client = None
            self._sdk = None
            self._configure_gemini(gemini_key)
            logger.info(
                "AIClient initialized with Gemini provider, model=%s (sdk=%s)",
                self.model, self._sdk,
            )
        else:
            # Fallback dummy provider – returns a static placeholder.
            self.provider = "dummy"
            self.model = model or "dummy-model"
            self._client = None
            self._sdk = None
            logger.info("AIClient initialized with dummy provider (Gemini key missing)")

    # ------------------------------------------------------------------
    # Provider setup
    # ------------------------------------------------------------------
    def _configure_gemini(self, api_key: str) -> None:
        """Create the Gemini client – prefer the modern ``google-genai`` SDK."""
        try:
            from google import genai  # type: ignore
            from google.genai import types  # type: ignore

            self._client = genai.Client(
                api_key=api_key,
                http_options=types.HttpOptions(timeout=int(self._timeout_s * 1000)),
            )
            self._sdk = "genai"
            return
        except ImportError:
            logger.warning(
                "google-genai not installed – falling back to the deprecated "
                "google-generativeai package. Run: pip install google-genai"
            )
        except Exception as exc:  # pragma: no cover
            logger.error("Failed to create Gemini client: %s", exc)

        # Legacy SDK fallback.
        try:
            import warnings
            with warnings.catch_warnings():
                warnings.filterwarnings("ignore", category=FutureWarning)
                import google.generativeai as genai  # type: ignore
            genai.configure(api_key=api_key)
            self._client = genai
            self._sdk = "legacy"
        except Exception as exc:  # pragma: no cover
            logger.error("Failed to configure legacy Gemini SDK: %s", exc)
            self._sdk = None

    # ------------------------------------------------------------------
    # Request building
    # ------------------------------------------------------------------
    @staticmethod
    def _build_contents(messages: list[dict]):
        """Convert a chat history into Gemini ``Content`` objects.

        Roles are mapped to Gemini's ``user``/``model`` convention and
        consecutive messages from the same role are merged, which the API
        requires for a well-formed conversation.
        """
        from google.genai import types  # type: ignore

        contents = []
        for msg in messages:
            role = msg.get("role", "user")
            content = (msg.get("content") or "").strip()
            if not content:
                continue
            gemini_role = "model" if role == "assistant" else "user"
            if contents and contents[-1].role == gemini_role:
                contents[-1].parts.append(types.Part.from_text(text="\n" + content))
            else:
                contents.append(
                    types.Content(
                        role=gemini_role,
                        parts=[types.Part.from_text(text=content)],
                    )
                )
        return contents

    @staticmethod
    def _flatten_prompt(messages: list[dict]) -> str:
        """Legacy-SDK path: build a single role-aware text prompt."""
        parts = []
        for msg in messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            label = "Assistant" if role == "assistant" else "User"
            parts.append(f"{label}: {content}")
        return "\n\n".join(parts)

    # ------------------------------------------------------------------
    # Error classification
    # ------------------------------------------------------------------
    @staticmethod
    def _is_retryable(exc: Exception) -> bool:
        text = str(exc).lower()
        if any(marker in text for marker in _PERMANENT_MARKERS):
            return False
        return any(marker in text for marker in _RETRYABLE_MARKERS)

    @staticmethod
    def _friendly_error(exc: Exception, model: str) -> str:
        """Turn an SDK exception into a short, actionable message."""
        text = str(exc)
        lowered = text.lower()
        if "quota" in lowered or "429" in lowered or "resource_exhausted" in lowered:
            return (
                "Google's quota for this model or API key is temporarily "
                "exhausted. Wait a moment and try again, or check your plan "
                "at https://ai.google.dev."
            )
        if "api key not valid" in lowered or "api_key_invalid" in lowered:
            return (
                "The Gemini API key was rejected. Check GEMINI_API_KEY in "
                "your .env file."
            )
        if "permission_denied" in lowered or "permission denied" in lowered:
            return "Permission denied for this model. Check your API key's access."
        if "not found" in lowered or "404" in lowered:
            return (
                f"Model '{model}' is not available for this API key. "
                "Set GEMINI_MODEL in .env to an available model."
            )
        if "deadline" in lowered or "timeout" in lowered or "timed out" in lowered:
            return "The request to Google timed out. Check your connection and try again."
        if "connection" in lowered or "network" in lowered:
            return "Could not reach Google's servers. Check your internet connection."
        # Truncate long SDK dumps so the chat bubble stays readable.
        snippet = text if len(text) <= 300 else text[:300] + "…"
        return snippet

    @staticmethod
    def _is_error_reply(result) -> bool:
        if not isinstance(result, str):
            return False
        return result.startswith("[Gemini Error:") or result.startswith("[Error:")

    # ------------------------------------------------------------------
    # Core request with retries
    # ------------------------------------------------------------------
    def _generate_sync(self, contents, system_instruction: str | None) -> str:
        """Perform one blocking generate_content call (no retries)."""
        if self._sdk == "genai":
            from google.genai import types  # type: ignore

            config = types.GenerateContentConfig(
                system_instruction=system_instruction,
                max_output_tokens=self._max_output_tokens,
            )
            response = self._client.models.generate_content(
                model=self.model,
                contents=contents,
                config=config,
            )
            text = getattr(response, "text", None)
            return text if text else str(response)

        # Legacy google-generativeai path.
        genai = self._client  # configured module
        model_kwargs = {}
        if system_instruction:
            model_kwargs["system_instruction"] = system_instruction
        gemini_model = genai.GenerativeModel(self.model, **model_kwargs)
        response = gemini_model.generate_content(self._flatten_prompt(contents))
        text = getattr(response, "text", None)
        return text if text else str(response)

    def _generate_with_retry(self, messages, system_instruction: str | None) -> str:
        """Call Gemini, retrying transient failures with backoff + jitter.

        ``messages`` is the raw chat history; the SDK-specific payload
        (structured Content objects vs. a flattened prompt) is built here.
        """
        payload = (
            self._build_contents(messages) if self._sdk == "genai" else messages
        )
        attempts = self._max_retries + 1
        last_exc: Exception | None = None
        for attempt in range(1, attempts + 1):
            try:
                return self._generate_sync(payload, system_instruction)
            except Exception as exc:  # noqa: BLE001 – classified below
                last_exc = exc
                if attempt >= attempts or not self._is_retryable(exc):
                    raise
                delay = min(2 ** (attempt - 1), 8) + random.uniform(0, 0.5)
                logger.warning(
                    "Gemini request failed (attempt %d/%d): %s – retrying in %.1fs",
                    attempt, attempts, exc, delay,
                )
                time.sleep(delay)
        raise last_exc  # pragma: no cover – loop always returns or raises

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def _cache_get(self, key: str) -> str | None:
        value = self._response_cache.get(key)
        if value is not None:
            self._response_cache.move_to_end(key)
        return value

    def _cache_put(self, key: str, value: str) -> None:
        self._response_cache[key] = value
        self._response_cache.move_to_end(key)
        while len(self._response_cache) > self._cache_size:
            self._response_cache.popitem(last=False)

    async def chat(self, messages, system_instruction: str | None = None):
        """Send a chat history to the LLM and return the assistant's reply.

        The (blocking) network call runs in a worker thread so the event
        loop – and therefore the GUI – stays responsive.
        """
        if not messages:
            return ""
        cache_key = json.dumps(
            {"model": self.model, "messages": messages, "system": system_instruction},
            sort_keys=True,
            default=str,
        )
        cached = self._cache_get(cache_key)
        if cached is not None:
            return cached

        if self.provider == "gemini" and self._sdk:
            try:
                result = await asyncio.to_thread(
                    self._generate_with_retry, messages, system_instruction
                )
            except Exception as exc:
                logger.error("Gemini request failed after retries: %s", exc)
                return f"[Gemini Error: {self._friendly_error(exc, self.model)}]"
        else:
            # Dummy path – simulate a short delay.
            await asyncio.sleep(0.05)
            result = "[Dummy AI response]"

        if not self._is_error_reply(result):
            self._cache_put(cache_key, result)
        return result

    def _iter_stream(self, messages, system_instruction: str | None):
        """Yield text chunks from Gemini (blocking generator)."""
        if self._sdk == "genai":
            from google.genai import types  # type: ignore

            contents = self._build_contents(messages)
            config = types.GenerateContentConfig(
                system_instruction=system_instruction,
                max_output_tokens=self._max_output_tokens,
            )
            stream = self._client.models.generate_content_stream(
                model=self.model,
                contents=contents,
                config=config,
            )
            for chunk in stream:
                text = getattr(chunk, "text", None)
                if text:
                    yield text
        else:  # legacy google-generativeai
            genai = self._client
            model_kwargs = {}
            if system_instruction:
                model_kwargs["system_instruction"] = system_instruction
            gemini_model = genai.GenerativeModel(self.model, **model_kwargs)
            for chunk in gemini_model.generate_content(
                self._flatten_prompt(messages), stream=True
            ):
                text = getattr(chunk, "text", None)
                if text:
                    yield text

    def stream_chat_sync(
        self,
        messages,
        on_chunk=None,
        system_instruction: str | None = None,
    ) -> str:
        """Stream a reply chunk-by-chunk; return the full text.

        ``on_chunk`` is called with the *accumulated* text so far after every
        received chunk – ideal for live UI updates. Resilience rules:

        - If the request fails **before the first chunk**, the call falls back
          to the retrying non-streaming path (so transient 429/503s recover).
        - If it fails **mid-stream**, the partial text is kept and an error
          note is appended; the result is not cached.
        """
        if not messages:
            return ""
        cache_key = json.dumps(
            {"model": self.model, "messages": messages, "system": system_instruction},
            sort_keys=True,
            default=str,
        )
        cached = self._cache_get(cache_key)
        if cached is not None:
            if on_chunk:
                on_chunk(cached)
            return cached

        if self.provider == "gemini" and self._sdk:
            parts: list[str] = []

            def _emit(text: str) -> None:
                if on_chunk:
                    on_chunk(text)

            try:
                for text in self._iter_stream(messages, system_instruction):
                    parts.append(text)
                    _emit("".join(parts))

                if not parts:
                    raise RuntimeError("Gemini returned an empty stream")
                result = "".join(parts)
                self._cache_put(cache_key, result)
                return result
            except Exception as exc:
                if parts:
                    # Mid-stream failure – keep what we have, don't cache.
                    logger.error("Gemini stream failed mid-stream: %s", exc)
                    return (
                        "".join(parts)
                        + f"\n\n[Gemini Error: {self._friendly_error(exc, self.model)}]"
                    )
                # Nothing received yet – retry via the resilient non-stream path.
                logger.warning("Gemini stream failed before first chunk: %s", exc)
                try:
                    result = self._generate_with_retry(messages, system_instruction)
                except Exception as exc2:
                    logger.error("Gemini request failed after retries: %s", exc2)
                    return f"[Gemini Error: {self._friendly_error(exc2, self.model)}]"
                if not self._is_error_reply(result):
                    self._cache_put(cache_key, result)
                _emit(result)
                return result

        # Dummy path – simulate a short delay, then emit the placeholder.
        time.sleep(0.05)
        result = "[Dummy AI response]"
        if on_chunk:
            on_chunk(result)
        self._cache_put(cache_key, result)
        return result

    def chat_sync(self, messages):
        """Synchronous wrapper around :meth:`chat` for scripts and features."""
        return asyncio.run(self.chat(messages))
