# ThinkWell AI Assistant

This repository contains the **ThinkWell** AI assistant application built with CustomTkinter and Claude API integration.

## Running the Application

To get the AI assistant up and running:

1. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure your LLM credentials**
   - For Anthropic Claude models, set the environment variable ``CLAUDE_API_KEY`` with your API key.
   - For Google Gemini models, set the environment variable ``GEMINI_API_KEY`` with your API key and optionally ``GEMINI_MODEL`` to select a model (default ``gemini-1.5-flash``).
   - For a local Ollama model, set ``OLLAMA_MODEL`` to the model name you wish to use (e.g. ``llama3:8b``) and ensure the Ollama server is running on ``http://localhost:11434``.
   - (Optional) The ``OPENAI_API_KEY`` variable is respected by the fallback OpenAI client if you prefer an OpenAI model.

   You can place these variables in the ``ai_assistant/.env`` file – the application loads it automatically.

3. **Launch the UI**
   ```bash
   python -m ai_assistant
   ```
   or
   ```bash
   python ai_assistant/main.py
   ```

   The program will start the CustomTkinter window, apply your saved theme, and you can begin chatting with the AI.

## Development

- **Duplicate‑method cleanup** – `ChatPanel.set_model` and `SideBar._clear_conversation` now have a single definition each.
- **Added `ANTHROPIC_MODEL`** constant in `config.py` with default `claude-3-5-sonnet-20241022`.
- **Logging** – Application now initializes a rotating file logger at startup (`setup_logger`).
- **Placeholder modules** – `reminder_system`, `voice_assistant`, and `web_search` now contain clear TODO comments.
- **Tests** – New test `tests/test_duplicate_methods.py` asserts that duplicate definitions are removed.
- **Documentation** – This README now includes a Development section describing recent changes.

Run the test suite with:
```bash
pytest -q
```

- **Duplicate‑method cleanup** – `ChatPanel.set_model` and `SideBar._clear_conversation` now have a single definition each.
- **Added `ANTHROPIC_MODEL`** constant in `config.py` with default `claude-3-5-sonnet-20241022`.
- **Logging** – Application now initializes a rotating file logger at startup (`setup_logger`).
- **Placeholder modules** – `reminder_system`, `voice_assistant`, and `web_search` now contain clear TODO comments.
- **Tests** – New test `tests/test_duplicate_methods.py` asserts that duplicate definitions are removed.
- **Documentation** – This README now includes a Development section describing recent changes.

Run the test suite with:
```bash
pytest -q
```
