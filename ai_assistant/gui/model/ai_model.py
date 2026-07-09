"""ai_model – wrapper for the AI client used by the view.

The controller can instantiate ``AIModel`` with a specific model identifier and
expose ``chat(history)`` as an async method. This decouples the view from direct
imports of ``AIClient`` and makes unit testing straightforward.
"""

from ai_assistant.ai.ai_client import AIClient

class AIModel:
    def __init__(self, model: str | None = None):
        self._client = AIClient(model=model)

    async def chat(self, history):
        return await self._client.chat(history)

    def set_model(self, model: str):
        self._client = AIClient(model=model)
