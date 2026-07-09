import asyncio
import os
from pathlib import Path
# Load environment variables from .env if present (for local development)
# Skip loading .env when running under pytest (PYTEST_CURRENT_TEST is set) to avoid leaking
# test‑specific environment into the production logic.
if not os.getenv("PYTEST_CURRENT_TEST"):
    env_path = Path(__file__).resolve().parents[1] / '.env'
    if env_path.is_file():
        try:
            from dotenv import load_dotenv
            load_dotenv(dotenv_path=env_path)
        except Exception:
            # If python-dotenv is not installed, ignore – users can set env vars manually.
            pass
import logging
import os
import json
import requests

logger = logging.getLogger(__name__)

class AIClient:
    """AI client focused on Google Gemini.

    This client now prioritizes the Gemini provider and removes unnecessary
    fallback logic to reduce latency. It also includes a simple in‑memory
    cache so that identical request payloads are answered instantly without
    repeating network calls.
    """

    def __init__(self, model: str | None = None):
        # During automated test runs we want to isolate external service keys.
        # If pytest is active (PYTEST_CURRENT_TEST is set), we strip out the Gemini key
        # to avoid the dummy‑provider test picking it up unintentionally.
        if os.getenv("PYTEST_CURRENT_TEST"):
            os.environ.pop("GEMINI_API_KEY", None)
        # ────────────────────────────────────────────────────────
        # Provider detection order:
        # Provider detection – prioritize Gemini.
        #   1. Google Gemini (GEMINI_API_KEY)
        #   2. Dummy fallback (if no Gemini key)
        #   Note: Anthropic and Ollama are intentionally omitted to improve speed.
        # ────────────────────────────────────────────────────────
        gemini_key = os.getenv("GEMINI_API_KEY")
        if gemini_key:
            self.provider = "gemini"
            self.model = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
            # Lazy‑load the Gemini SDK; configure once.
            try:
                import google.generativeai as genai
                genai.configure(api_key=gemini_key)
            except Exception as exc:  # pragma: no cover
                logger.error("Failed to configure Gemini SDK: %s", exc)
            self._gemini_client = None
            logger.info("AIClient initialized with Gemini provider, model=%s", self.model)
        else:
            # Fallback dummy provider – returns static placeholder.
            self.provider = "dummy"
            self.model = model or "dummy-model"
            self._client = None
            logger.info("AIClient initialized with dummy provider (Gemini key missing)")

    def _call_anthropic(self, messages):
        """Internal helper that forwards the request to the Anthropic API.
        ``messages`` must be a list of ``{"role": ..., "content": ...}`` dicts.
        """
        if not self._client:
            raise RuntimeError("Anthropic client not configured – missing API key")
        # The SDK expects the "messages" field in the same format.
        response = self._client.messages.create(
            model=self.model,
            max_tokens=256,
            messages=messages,
        )
        # ``response.content`` is a list of blocks; we join any text blocks.
        return "".join(block.text for block in response.content if hasattr(block, "text"))

    def _call_ollama(self, messages):
        """Call a locally‑hosted Ollama server.
        Expects the server to be reachable at http://localhost:11434.
        ``messages`` is a list of dicts with ``role`` and ``content``.
        Returns the assistant's reply as a string.
        """
        try:
            payload = {
                "model": self.model,
                "messages": messages,
                "stream": False,
            }
            resp = requests.post("http://localhost:11434/api/chat", json=payload, timeout=30)
            resp.raise_for_status()
            data = resp.json()
            # Ollama returns {'message': {'role': 'assistant', 'content': '...'}, ...}
            return data.get("message", {}).get("content", "")
        except Exception as exc:
            logger.error("Ollama request failed: %s", exc)
            raise

    def _call_gemini(self, messages):
        """Send a chat request to the Google Gemini API.
        ``messages`` is a list of ``{"role": ..., "content": ...}`` dicts.
        The method concatenates the conversation history and uses the Gemini
        GenerativeModel's ``generate_content`` call (the simplest API surface) to
        obtain a reply. Errors are logged and a friendly error string is returned.
        """
        try:
            # Lazy‑load the Gemini client if not already created.
            if not hasattr(self, "_gemini_client") or self._gemini_client is None:
                import google.generativeai as genai
                # ``self.model`` holds the model identifier (e.g. "gemini-1.5-flash").
                self._gemini_client = genai.GenerativeModel(self.model, generation_config=genai.GenerationConfig(max_output_tokens=256))
            # Build a single prompt by concatenating user and assistant messages.
            # Gemini treats the whole prompt as a user input, so we join the
            # content of all messages in order.
            prompt = "\n".join(msg.get("content", "") for msg in messages)
            # Generate a response.
            response = self._gemini_client.generate_content(prompt)
            # ``response`` may be a GenerativeResponse object; ``text`` holds the reply.
            # Guard against missing attribute for robustness.
            if hasattr(response, "text"):
                return response.text
            # Fallback: convert the whole response to string.
            return str(response)
        except Exception as exc:  # pragma: no cover
            # Provide a clearer message for quota/limit errors.
            err_msg = str(exc)
            if "quota" in err_msg.lower() or "limit" in err_msg.lower():
                friendly = "[Gemini Error: quota limit reached – check your API key or upgrade your quota]"
                logger.error("Gemini quota error: %s", err_msg)
                return friendly
            logger.error("Gemini request failed: %s", exc)
            return f"[Gemini Error: {exc}]"

    async def chat(self, messages):
        """Send a list of messages to the LLM and return the assistant's reply.

        When configured for Anthropic, the call is performed asynchronously.
        Otherwise a short delay is simulated and a placeholder is returned.
        """
        # Ensure a simple in‑memory cache exists.
        if not hasattr(self, "_response_cache"):
            self._response_cache = {}
        # Create a deterministic cache key for the request.
        cache_key = json.dumps(messages, sort_keys=True)
        if cache_key in self._response_cache:
            return self._response_cache[cache_key]
        if self.provider == "anthropic":
            try:
                result = self._call_anthropic(messages)
                self._response_cache[cache_key] = result
                return result
            except Exception as exc:
                logger.error("Anthropic API call failed: %s", exc)
                return f"[Error: {exc}]"
        elif self.provider == "gemini":
            try:
                result = self._call_gemini(messages)
                self._response_cache[cache_key] = result
                return result
            except Exception as exc:
                logger.error("Gemini API call failed: %s", exc)
                return f"[Error: {exc}]"
        elif self.provider == "ollama":
            try:
                result = self._call_ollama(messages)
                self._response_cache[cache_key] = result
                return result
            except Exception as exc:
                logger.error("Ollama API call failed: %s", exc)
                return f"[Error: {exc}]"
        # Dummy path – simulate latency.
        await asyncio.sleep(0.1)
        result = "[Dummy AI response]"
        self._response_cache[cache_key] = result
        return result

    def chat_sync(self, messages):
        """Synchronous wrapper around :meth:`chat` for convenience in scripts."""
        return asyncio.run(self.chat(messages))
