import asyncio
import logging

logger = logging.getLogger(__name__)

class AIClient:
    """Very small dummy client used when no API keys are configured.
    It implements the same ``chat`` coroutine used by the UI and simply returns
    a static placeholder string.
    """
    def __init__(self, model: str | None = None):
        self.provider = "dummy"
        self.model = model or "dummy-model"
        logger.info("AIClient initialized with dummy provider")

    async def chat(self, messages):
        # Simulate a short async delay then return a fixed response.
        await asyncio.sleep(0.1)
        return "[Dummy AI response]"

    def chat_sync(self, messages):
        # Synchronous wrapper for convenience.
        return asyncio.run(self.chat(messages))
