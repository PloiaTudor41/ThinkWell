'''Simple command-line interface for the ThinkWell AI Assistant.

This script provides a minimal REPL that sends user messages to the
`AIClient` and prints the assistant's response. It is useful when the
graphical UI cannot be launched (e.g., missing `customtkinter`) or when you
just want a quick test from the terminal.

Make sure the environment variable ``CLAUDE_API_KEY`` is set to a valid
Anthropic API key. If the variable is not present the client falls back to the
dummy implementation which returns a placeholder response.
'''

import os
import sys
import asyncio

# Ensure the project root is on the import path so ``ai_assistant`` can be imported.
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from ai_assistant.ai.ai_client import AIClient

async def chat_loop(client: AIClient) -> None:
    """Run an asynchronous REPL that reads user input and prints the AI response."""
    history = []
    print("ThinkWell AI Assistant - type your message and press Enter.\nType 'exit' or Ctrl-D to quit.\n")
    while True:
        try:
            user_input = input("You: ")
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break
        if user_input.strip().lower() == "exit":
            print("Goodbye!")
            break
        if not user_input.strip():
            continue
        history.append({"role": "user", "content": user_input})
        try:
            reply = await client.chat(history)
        except Exception as exc:
            reply = f"[Error: {exc}]"
        print(f"Assistant: {reply}\n")
        history.append({"role": "assistant", "content": reply})

def main() -> None:
    client = AIClient()
    try:
        asyncio.run(chat_loop(client))
    except RuntimeError:
        # Handles case where an event loop is already running (e.g., in some IDEs).
        loop = asyncio.get_event_loop()
        loop.run_until_complete(chat_loop(client))

if __name__ == "__main__":
    main()
