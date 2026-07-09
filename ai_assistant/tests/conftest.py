"""Test fixtures for ThinkWell AI Assistant.

Provides a temporary data directory and patches the TASKS_FILE path so that
unit tests never touch the real user data.
"""

import os
import shutil
from pathlib import Path
import pytest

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
