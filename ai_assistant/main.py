'''Entry point for the ThinkWell AI Assistant.

This script loads environment variables from the project ``.env`` file (if present) and
starts the GUI defined in ``ai_assistant/gui/app.py``.

Running ``python -m ai_assistant`` or ``python ai_assistant/main.py`` will launch the
application.
'''

import pathlib
import sys

# Load ``.env`` configuration (API keys, model overrides, etc.)
try:
    from dotenv import load_dotenv  # type: ignore
except ImportError:  # pragma: no cover
    # ``python-dotenv`` is optional – the app can still run without it.
    load_dotenv = None

if load_dotenv:
    env_path = pathlib.Path(__file__).resolve().parent / ".env"
    load_dotenv(dotenv_path=env_path)
 
# Import the GUI bootstrap module. ``app.py`` configures CustomTkinter, applies the
# user's saved theme/model settings and starts the Tk event loop.
# Importing the module has the side‑effect of launching the UI.
try:
    from .gui import app  # noqa: F401  (import triggers the UI launch)
except Exception as exc:  # pragma: no cover
    # Provide a clear error message if the GUI cannot start – for example when
    # ``customtkinter`` is missing.
    print(f"Failed to start ThinkWell AI Assistant: {exc}", file=sys.stderr)
    sys.exit(1)

