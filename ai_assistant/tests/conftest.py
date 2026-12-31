"""Test fixtures for ThinkWell AI Assistant.

Provides a temporary data directory and patches the TASKS_FILE path so that
unit tests never touch the real user data.
"""

import os
import shutil
from pathlib import Path
import pytest

@pytest.fixture(autouse=True)
def isolate_api_keys(monkeypatch):
    """Strip real API keys so tests never hit live services.

    Some modules (e.g. ``ai_assistant.main``) load the project ``.env`` file,
    which sets a real ``GEMINI_API_KEY`` in the environment. This fixture runs
    for every test and removes the keys; tests that need a key can set one
    themselves via ``monkeypatch.setenv`` (which runs after this fixture).
    """
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_MODEL", raising=False)
    monkeypatch.delenv("CLAUDE_API_KEY", raising=False)
    yield


@pytest.fixture(autouse=True)
def temp_data_dir(tmp_path, monkeypatch):
    """Create a temporary ``data`` directory and point the app to it.

    The fixture runs automatically for every test.
    """
    # Create a temporary data folder structure.
    data_dir = tmp_path / "data"
    data_dir.mkdir(parents=True, exist_ok=True)

    # Patch the TASKS_FILE constant used by TaskManager.
    from ai_assistant.features import task_manager as tm
    monkeypatch.setattr(tm, "TASKS_FILE", data_dir / "tasks.json")

    # Yield control back to the test.
    yield

    # Cleanup is handled automatically by pytest's tmp_path.
