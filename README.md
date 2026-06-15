# ThinkWell AI Assistant

**ThinkWell** is a lightweight AI‑assistant desktop application built with Python and CustomTkinter. It provides a clean, macOS‑inspired UI for chatting with Claude (or other LLMs) and includes handy productivity features such as:

- **PDF summariser** – quickly extract key points from documents.
- **Notes manager** – store and retrieve short notes.
- **Pomodoro timer** – integrated focus‑session timer.
- **Voice assistant** – optional speech‑to‑text interaction.

---

## Table of Contents
- [Installation](#installation)
- [Quick Start](#quick-start)
- [Features Overview](#features-overview)
- [Configuration](#configuration)
- [Troubleshooting](#troubleshooting)
- [Contributing](#contributing)
- [Security Policy](#security-policy)

---

## Installation

1. **Clone the repository** (or download a release zip):
   ```bash
   git clone https://github.com/your‑org/thinkwell.git
   cd thinkwell
   ```
2. **Create a virtual environment** (recommended):
   ```bash
   python -m venv .venv
   .\.venv\Scripts\activate   # PowerShell
   ```
3. **Install dependencies**:
   ```bash
   pip install -r ai_assistant/requirements.txt
   ```
4. **(Optional) Build a Windows executable** – see the *Packaging* section below.

---

## Quick Start

```bash
python -m ai_assistant.gui.app
```

The GUI will launch. Type a message in the bottom entry field and press **Send** (or **Enter**) to get a response from the dummy AI client. When you have an API key for Claude, set the `CLAUDE_API_KEY` environment variable – the client will automatically switch to the real service.

---

## Features Overview

| Feature | Description |
|---------|-------------|
| **Chat** | Conversational UI backed by `AIClient`. |
| **PDF Summariser** | Upload a PDF and receive a concise summary. |
| **Notes Manager** | Create, edit, and persist short notes. |
| **Pomodoro Timer** | Focus‑session timer with customizable lengths. |
| **Voice Assistant** | Speech‑to‑text input (requires microphone). |

---

## Configuration

The app reads configuration from `ai_assistant/config.py` and environment variables:
- `CLAUDE_API_KEY` – your Claude API key.
- `THEME` – `light` or `dark` (default is `light`).
- Other future options are documented in the `Config` class.

---

## Troubleshooting

- **GUI fails to start** – Ensure you have **CustomTkinter** installed (`pip install customtkinter`).
- **API errors** – Verify `CLAUDE_API_KEY` is set and has a valid value.
- **Missing fonts** – On Windows, the default system fonts should work; if you see garbled text, install the latest Windows updates.

---

## Contributing

1. Fork the repository.
2. Create a feature branch.
3. Write tests and ensure they pass (`make security-scan && pytest`).
4. Open a Pull Request.

All contributions are expected to pass the CI security checks (Bandit, Safety, Semgrep).

---

## Security Policy

Please see the dedicated [SECURITY.md](SECURITY.md) for vulnerability reporting guidelines.
