"""Task manager feature.

Provides a simple JSON‑backed task list and helpers to create, update, and
persist tasks. The implementation now supports optional ``due_date``, ``priority``
(``"low"``, ``"medium"``, ``"high"``), ``tags`` (list of strings), and nested
sub‑tasks. Export and import helpers are also provided.
"""

import json
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any, Optional

# Path to the JSON file storing tasks (located in the project ``data`` directory).
TASKS_FILE = Path(__file__).resolve().parents[2] / "data" / "tasks.json"
class TaskManager:
    """Manage user‑defined tasks stored in a JSON file.

    Each task is a dictionary with the following schema:
    ```json
    {
        "title": "string",
        "description": "string",
        "completed": false,
        "created_at": "2026-06-21T12:34:56Z",
        "due_date": "2026-07-01",          // optional ISO‑8601 date
        "priority": "low|medium|high",   // optional
        "tags": ["tag1", "tag2"],        // optional list of strings
        "subtasks": [<task dict>, ...]     // optional nested list
    }
    ```
    ``subtasks`` follow the same schema recursively, allowing an arbitrary depth of
    nesting.
    """

    def __init__(self) -> None:
        # Ensure the data directory exists.
        self._ensure_data_dir()
        # Load existing tasks or start with an empty list.
        self.tasks: List[Dict[str, Any]] = self._load_tasks()

    # ---------------------------------------------------------------------
    # File handling helpers
    # ---------------------------------------------------------------------
    def _ensure_data_dir(self) -> None:
        data_dir = TASKS_FILE.parent
        data_dir.mkdir(parents=True, exist_ok=True)

    def _load_tasks(self) -> List[Dict[str, Any]]:
        if TASKS_FILE.is_file():
            try:
                with TASKS_FILE.open("r", encoding="utf-8") as f:
                    data = json.load(f)
                    if isinstance(data, list):
                        return data
            except Exception:
                # Corrupted file – start fresh.
                pass
        return []

    def _save_tasks(self) -> None:
        with TASKS_FILE.open("w", encoding="utf-8") as f:
            json.dump(self.tasks, f, indent=2, ensure_ascii=False)

    # ---------------------------------------------------------------------
    # Core task operations
    # ---------------------------------------------------------------------
    def _build_base_task(
        self,
        title: str,
        description: str,
        due_date: Optional[str] = None,
        completed: bool = False,
        priority: Optional[str] = None,
        tags: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Create a task dict with common fields.

        ``priority`` must be one of ``"low"``, ``"medium"``, ``"high"`` if provided.
        ``tags`` are stored as a list of unique strings.
        """
        task: Dict[str, Any] = {
            "title": title,
            "description": description,
            "completed": completed,
            "created_at": datetime.utcnow().isoformat() + "Z",
        }
        if due_date:
            task["due_date"] = due_date
        if priority:
            if priority not in {"low", "medium", "high"}:
                raise ValueError("priority must be 'low', 'medium' or 'high'")
            task["priority"] = priority
        if tags:
            # Deduplicate while preserving order
            seen = set()
            task["tags"] = [t for t in tags if not (t in seen or seen.add(t))]
        return task

    def add_task(
        self,
        title: str,
        description: str,
        due_date: Optional[str] = None,
        completed: bool = False,
        priority: Optional[str] = None,
        tags: Optional[List[str]] = None,
    ) -> None:
        """Append a new top‑level task and persist it.

        ``due_date`` should be an ISO‑8601 date string (e.g. ``"2026-07-01"``).
        ``priority`` is optional – if supplied it must be ``"low"``, ``"medium"`` or
        ``"high"``.
        ``tags`` is a list of strings; duplicates are ignored.
        """
        task = self._build_base_task(
            title, description, due_date, completed, priority, tags
        )
        self.tasks.append(task)
        self._save_tasks()

    def add_subtask(
        self,
        parent_index: int,
        title: str,
        description: str,
        due_date: Optional[str] = None,
        completed: bool = False,
        priority: Optional[str] = None,
        tags: Optional[List[str]] = None,
    ) -> None:
        """Add a sub‑task to an existing top‑level task.

        ``parent_index`` refers to the index in ``self.tasks``. Sub‑tasks are stored
        under the ``"subtasks"`` key as a list. If the parent does not have a
        ``subtasks`` list yet it is created automatically.
        """
        if not (0 <= parent_index < len(self.tasks)):
            raise IndexError("parent task index out of range")
        subtask = self._build_base_task(
            title, description, due_date, completed, priority, tags
        )
        parent = self.tasks[parent_index]
        parent.setdefault("subtasks", []).append(subtask)
        self._save_tasks()

    def add_task_from_text(self, text: str) -> None:
        """Create a task from a block of assistant output.

        The first non‑empty line becomes the title, the remainder the description.
        """
        lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
        if not lines:
            return
        title = lines[0][:100]
        description = "\n".join(lines[1:]) if len(lines) > 1 else ""
        self.add_task(title, description)

    def list_tasks(self) -> List[Dict[str, Any]]:
        """Return a shallow copy of the task list (read‑only)."""
        return list(self.tasks)

    def delete_task(self, index: int) -> None:
        """Delete the task at *index* and persist the change."""
        if 0 <= index < len(self.tasks):
            del self.tasks[index]
            self._save_tasks()

    def clear_all(self) -> None:
        """Remove all tasks – useful for tests or a full reset."""
        self.tasks = []
        self._save_tasks()

    def toggle_completed(self, index: int) -> None:
        """Flip the ``completed`` flag for the task at *index* and save."""
        if 0 <= index < len(self.tasks):
            self.tasks[index]["completed"] = not self.tasks[index].get("completed", False)
            self._save_tasks()

    # ---------------------------------------------------------------------
    # Additional attribute helpers
    # ---------------------------------------------------------------------
    def set_priority(self, index: int, priority: str) -> None:
        """Set the priority for a task.

        ``priority`` must be ``"low"``, ``"medium"`` or ``"high"``.
        """
        if priority not in {"low", "medium", "high"}:
            raise ValueError("priority must be 'low', 'medium' or 'high'")
        if 0 <= index < len(self.tasks):
            self.tasks[index]["priority"] = priority
            self._save_tasks()

    def add_tags(self, index: int, tags: List[str]) -> None:
        """Add tags to a task, deduplicating existing entries."""
        if 0 <= index < len(self.tasks):
            existing = set(self.tasks[index].get("tags", []))
            new_tags = [t for t in tags if t not in existing]
            if new_tags:
                self.tasks[index].setdefault("tags", []).extend(new_tags)
                self._save_tasks()

    def remove_tags(self, index: int, tags: List[str]) -> None:
        """Remove specific tags from a task if they exist."""
        if 0 <= index < len(self.tasks):
            current = self.tasks[index].get("tags", [])
            filtered = [t for t in current if t not in tags]
            if filtered != current:
                self.tasks[index]["tags"] = filtered
                self._save_tasks()

    # ---------------------------------------------------------------------
    # Export / Import utilities
    # ---------------------------------------------------------------------
    def export_tasks(self, fmt: str = "md", output_dir: Optional[Path] = None) -> Path:
        """Export the current task list.

        * ``fmt`` – ``"md"`` for a human‑readable markdown file, ``"json"`` for a
          raw JSON dump.
        * ``output_dir`` – directory to write the export to; defaults to the
          project ``data`` folder.
        Returns the path of the written file.
        """
        out_dir = output_dir or TASKS_FILE.parent
        out_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        if fmt == "json":
            out_path = out_dir / f"tasks_export_{timestamp}.json"
            with out_path.open("w", encoding="utf-8") as f:
                json.dump(self.tasks, f, indent=2, ensure_ascii=False)
        else:  # markdown
            out_path = out_dir / f"tasks_export_{timestamp}.md"
            with out_path.open("w", encoding="utf-8") as f:
                for i, task in enumerate(self.tasks, 1):
                    f.write(f"## Task {i}: {task.get('title','') }\n")
                    f.write(f"**Description:** {task.get('description','')}\n\n")
                    if task.get("due_date"):
                        f.write(f"**Due:** {task['due_date']}\n\n")
                    if task.get("priority"):
                        f.write(f"**Priority:** {task['priority']}\n\n")
                    if task.get("tags"):
                        f.write(f"**Tags:** {', '.join(task['tags'])}\n\n")
                    f.write("---\n\n")
        return out_path

    def import_tasks(self, import_path: Path) -> None:
        """Import tasks from a JSON file, replacing the current list.

        The file must contain a JSON array of task objects compatible with the
        internal schema. On success the current ``self.tasks`` list is replaced
        and persisted.
        """
        if not import_path.is_file():
            raise FileNotFoundError(f"Import file not found: {import_path}")
        with import_path.open("r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, list):
            raise ValueError("Import file must contain a JSON list of tasks")
        # Basic validation – ensure each entry is a dict with required keys.
        for entry in data:
            if not isinstance(entry, dict) or "title" not in entry:
                raise ValueError("Invalid task entry in import file")
        self.tasks = data
        self._save_tasks()
