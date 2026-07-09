# Quick test for Gemini integration

import os
from ai_assistant.ai.ai_client import AIClient

# Ensure the GEMINI_API_KEY env var is set before running this script.
# Example (PowerShell):
#   $env:GEMINI_API_KEY = "YOUR_GEMINI_API_KEY"
# Optionally, you can set GEMINI_MODEL (default is "gemini-1.5-flash")

client = AIClient()

# Simple one‑turn conversation
messages = [{"role": "user", "content": "Hello, what model am I talking to?"}]

# Use the synchronous wrapper for convenience.
response = client.chat_sync(messages)
print("Assistant reply:", response)
