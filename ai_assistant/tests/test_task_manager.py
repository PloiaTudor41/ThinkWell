"""Unit tests for the TaskManager feature.

Covers adding tasks with priority/tags, exporting to markdown, and importing back.
"""

import os
from pathlib import Path
import pytest
from datetime import datetime

from ai_assistant.features.task_manager import TaskManager

def test_add_task_with_priority_and_tags():
    tm = TaskManager()
    tm.clear_all()
    tm.add_task("Test title", "Test description", priority="high", tags=["bug", "urgent"])
    assert len(tm.tasks) == 1
    task = tm.tasks[0]
    assert task["title"] == "Test title"
    assert task["priority"] == "high"
    assert task["tags"] == ["bug", "urgent"]

def test_export_and_import_tasks(tmp_path, monkeypatch):
    # Ensure TASKS_FILE points to a temporary location (patched by conftest, but double‑check)
    from ai_assistant.features import task_manager as tm_mod
    monkeypatch.setattr(tm_mod, "TASKS_FILE", tmp_path / "data" / "tasks.json")

    manager = TaskManager()
    manager.clear_all()
    manager.add_task("Task A", "Desc A", priority="low", tags=["alpha"])
    manager.add_task("Task B", "Desc B", due_date="2026-12-31")

    # Export to markdown (replicating the sidebar export logic)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_path = tmp_path / f"tasks_{timestamp}.md"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8") as f:
        for t in manager.list_tasks():
            title = t.get("title", "(no title)")
            desc = t.get("description", "")
            f.write(f"## {title}\n{desc}\n\n")
    assert out_path.is_file()

    # Now import using the TaskManager import logic (similar to sidebar import).
    # We'll read the markdown file and feed it to a fresh manager.
    new_manager = TaskManager()
    new_manager.clear_all()
    # Simple parser used in the sidebar: lines starting with ## start a new task.
    with out_path.open("r", encoding="utf-8") as f:
        content = f.read()
    tasks = []
    current = None
    for line in content.splitlines():       
        if line.startswith("##"):
            if current:
                tasks.append(current)
            current = {"title": line.lstrip("# ").strip(), "description": ""}
        else:
            if current:
                current["description"] += line + "\n"
    if current:
        tasks.append(current)
    for t in tasks:
        new_manager.add_task(t["title"], t["description"].strip())
    assert len(new_manager.tasks) == 2
    assert new_manager.tasks[0]["title"] == "Task A"
    assert new_manager.tasks[1]["title"] == "Task B"
