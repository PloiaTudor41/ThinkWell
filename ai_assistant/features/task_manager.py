"""Task manager feature.

Provides a JSON‑backed task list with rich task metadata and helpers to
create, update, filter, validate, import and export tasks.

Task schema (all fields except ``title`` are optional)::

    {
        "id": "uuid4",                      # stable identifier
        "title": "string",
        "description": "string",
        "completed": false,
        "created_at": "2026-06-21T12:34:56Z",
        "updated_at": "2026-06-21T12:34:56Z",
        "due_date": "2026-07-01",           # ISO‑8601 date
        "priority": "low|medium|high",
        "tags": ["tag1", "tag2"],
        "attachments": [{"name": ..., "path": ..., "type": ..., "size": ...}],
        "links": [{"url": ..., "description": ..., "type": ...}],
        "time_entries": [{"start": ..., "end": ..., "note": ...}],
        "estimated_time": 30,               # minutes
        "actual_time": 45,                  # minutes
        "start_time": "...Z", "end_time": "...Z",
        "dependencies": ["task-id-or-title", ...],
        "template": "Template name",
        "recurrence": {"interval": "daily|weekly|monthly|yearly", "until": "..."},
        "subtasks": [<task dict>, ...]      # recursive
    }

Import/export supports ``json``, ``csv``, ``xml`` and ``markdown``. Complex
fields (attachments, links, time entries, dependencies, recurrence, subtasks)
survive round‑trips in every format – they are JSON‑encoded inside the flat
formats and nested in XML/markdown.
"""

import csv
import io
import json
import re
import uuid
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

try:
    # Prefer defusedxml: protects XML import against entity/billion-laughs attacks.
    from defusedxml.ElementTree import parse as _xml_parse
except ImportError:  # pragma: no cover – fallback when defusedxml is unavailable
    from xml.etree.ElementTree import parse as _xml_parse  # nosec B314

# Path to the JSON file storing tasks (located in the project ``data`` directory).
TASKS_FILE = Path(__file__).resolve().parents[2] / "data" / "tasks.json"

VALID_PRIORITIES = {"low", "medium", "high"}
VALID_RECURRENCE = {"daily", "weekly", "monthly", "yearly"}
# Fields holding structured (non-scalar) data – JSON‑encoded in flat formats.
COMPLEX_FIELDS = (
    "attachments", "links", "time_entries", "dependencies", "subtasks", "recurrence",
)
# Simple scalar columns (tags are handled separately: joined with ";").
SCALAR_FIELDS = (
    "id", "title", "description", "completed", "created_at", "updated_at",
    "due_date", "priority", "estimated_time", "actual_time",
    "start_time", "end_time", "template",
)
_URL_RE = re.compile(r"^https?://\S+$", re.IGNORECASE)
_MAX_DEPTH = 25


def _utc_now_iso() -> str:
    """Current UTC time as an ISO‑8601 string with a ``Z`` suffix."""
    return (
        datetime.now(timezone.utc)
        .isoformat(timespec="seconds")
        .replace("+00:00", "Z")
    )


def _normalize_ts(value: Any) -> Any:
    """Normalize an ISO‑8601 timestamp to UTC with a ``Z`` suffix.

    Naive timestamps are assumed to be UTC already.
    """
    if value in (None, ""):
        return value
    if not isinstance(value, str):
        raise ValueError(f"timestamp must be a string, got {type(value).__name__}")
    text = value.strip()
    try:
        dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"invalid timestamp: {value!r}") from exc
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _parse_bool(value: Any) -> bool:
    """Interpret the many boolean spellings used by flat export formats."""
    if isinstance(value, bool):
        return value
    if value is None:
        return False
    text = str(value).strip().lower()
    if text in ("true", "1", "yes", "y", "on"):
        return True
    if text in ("false", "0", "no", "n", "off", ""):
        return False
    raise ValueError(f"cannot interpret {value!r} as a boolean")


def _parse_number(value: Any) -> Optional[float]:
    if value in (None, ""):
        return None
    number = float(value)
    if number < 0:
        raise ValueError(f"time values must be non-negative, got {value!r}")
    return int(number) if number.is_integer() else number


class TaskManager:
    """Manage user‑defined tasks stored in a JSON file."""

    def __init__(self) -> None:
        # Ensure the data directory exists.
        self._ensure_data_dir()
        # Load existing tasks or start with an empty list.
        self.tasks: List[Dict[str, Any]] = self._load_tasks()
        # Guarantee every stored task has a stable id (legacy files).
        self._ensure_ids()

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

    def _ensure_ids(self) -> None:
        """Assign missing ids recursively so every task is addressable."""

        def walk(task: Dict[str, Any]) -> None:
            if not isinstance(task, dict):
                return
            if not task.get("id"):
                task["id"] = str(uuid.uuid4())
            for sub in task.get("subtasks", []) or []:
                walk(sub)

        for task in self.tasks:
            walk(task)

    # ---------------------------------------------------------------------
    # Validation
    # ---------------------------------------------------------------------
    def _validate_task(self, task: Any, _path: str = "task", _depth: int = 0) -> Dict[str, Any]:
        """Validate (and lightly normalize) one task dict, recursively.

        Raises ``ValueError`` with a readable message on the first problem.
        Timestamp fields are normalized in place to UTC ``Z`` form.
        """
        if _depth > _MAX_DEPTH:
            raise ValueError(f"{_path}: task nesting too deep")
        if not isinstance(task, dict):
            raise ValueError(f"{_path}: task must be an object")

        title = task.get("title")
        if not isinstance(title, str) or not title.strip():
            raise ValueError(f"{_path}: 'title' is required and must be a non-empty string")

        if "description" in task and not isinstance(task["description"], str):
            raise ValueError(f"{_path}: 'description' must be a string")

        if "completed" in task:
            task["completed"] = _parse_bool(task["completed"])

        if task.get("priority") is not None and task["priority"] not in VALID_PRIORITIES:
            raise ValueError(
                f"{_path}: priority must be one of {sorted(VALID_PRIORITIES)}"
            )

        # Normalize timestamps.
        for field in ("created_at", "updated_at", "start_time", "end_time"):
            if task.get(field):
                try:
                    task[field] = _normalize_ts(task[field])
                except ValueError as exc:
                    raise ValueError(f"{_path}: {exc}") from exc

        if task.get("start_time") and task.get("end_time"):
            if task["start_time"] > task["end_time"]:
                raise ValueError(f"{_path}: start_time must be before end_time")

        # Time estimates.
        for field in ("estimated_time", "actual_time"):
            if task.get(field) is not None:
                try:
                    task[field] = _parse_number(task[field])
                except ValueError as exc:
                    raise ValueError(f"{_path}: {exc}") from exc

        # Tags.
        if "tags" in task:
            tags = task["tags"]
            if not isinstance(tags, list) or not all(isinstance(t, str) for t in tags):
                raise ValueError(f"{_path}: 'tags' must be a list of strings")

        # Attachments: require name + path; optional type/size.
        if task.get("attachments"):
            attachments = task["attachments"]
            if not isinstance(attachments, list):
                raise ValueError(f"{_path}: 'attachments' must be a list")
            for i, att in enumerate(attachments):
                where = f"{_path}.attachments[{i}]"
                if not isinstance(att, dict):
                    raise ValueError(f"{where}: attachment must be an object")
                if not att.get("name") or not isinstance(att.get("name"), str):
                    raise ValueError(f"{where}: attachment requires a 'name'")
                if not att.get("path") or not isinstance(att.get("path"), str):
                    raise ValueError(f"{where}: attachment requires a 'path'")
                if att.get("size") is not None:
                    try:
                        size = float(att["size"])
                    except (TypeError, ValueError) as exc:
                        raise ValueError(f"{where}: 'size' must be a number") from exc
                    if size < 0:
                        raise ValueError(f"{where}: 'size' must be non-negative")
                    att["size"] = size
                if att.get("type") is not None and not isinstance(att["type"], str):
                    raise ValueError(f"{where}: 'type' must be a string")

        # Links: require a valid http(s) URL.
        if task.get("links"):
            links = task["links"]
            if not isinstance(links, list):
                raise ValueError(f"{_path}: 'links' must be a list")
            for i, link in enumerate(links):
                where = f"{_path}.links[{i}]"
                if not isinstance(link, dict):
                    raise ValueError(f"{where}: link must be an object")
                url = link.get("url")
                if not isinstance(url, str) or not _URL_RE.match(url.strip()):
                    raise ValueError(f"{where}: link requires a valid http(s) 'url'")
                link["url"] = url.strip()
                for field in ("description", "type"):
                    if link.get(field) is not None and not isinstance(link[field], str):
                        raise ValueError(f"{where}: '{field}' must be a string")

        # Time entries: start/end required, start before end.
        if task.get("time_entries"):
            entries = task["time_entries"]
            if not isinstance(entries, list):
                raise ValueError(f"{_path}: 'time_entries' must be a list")
            for i, entry in enumerate(entries):
                where = f"{_path}.time_entries[{i}]"
                if not isinstance(entry, dict):
                    raise ValueError(f"{where}: time entry must be an object")
                for field in ("start", "end"):
                    if not entry.get(field):
                        raise ValueError(f"{where}: time entry requires '{field}'")
                    try:
                        entry[field] = _normalize_ts(entry[field])
                    except ValueError as exc:
                        raise ValueError(f"{where}: {exc}") from exc
                if entry["start"] > entry["end"]:
                    raise ValueError(f"{where}: time entry start must be before end")
                if entry.get("note") is not None and not isinstance(entry["note"], str):
                    raise ValueError(f"{where}: 'note' must be a string")

        # Dependencies: list of strings (task ids or titles).
        if task.get("dependencies"):
            deps = task["dependencies"]
            if not isinstance(deps, list) or not all(isinstance(d, str) for d in deps):
                raise ValueError(f"{_path}: 'dependencies' must be a list of strings")

        # Recurrence.
        if task.get("recurrence"):
            rec = task["recurrence"]
            if not isinstance(rec, dict):
                raise ValueError(f"{_path}: 'recurrence' must be an object")
            interval = rec.get("interval")
            if interval not in VALID_RECURRENCE:
                raise ValueError(
                    f"{_path}: recurrence interval must be one of {sorted(VALID_RECURRENCE)}"
                )
            if rec.get("until"):
                try:
                    rec["until"] = _normalize_ts(rec["until"])
                except ValueError as exc:
                    raise ValueError(f"{_path}: recurrence {exc}") from exc

        if task.get("template") is not None and not isinstance(task["template"], str):
            raise ValueError(f"{_path}: 'template' must be a string")

        # Subtasks – recursively validated.
        if task.get("subtasks"):
            subtasks = task["subtasks"]
            if not isinstance(subtasks, list):
                raise ValueError(f"{_path}: 'subtasks' must be a list")
            for i, sub in enumerate(subtasks):
                self._validate_task(sub, f"{_path}.subtasks[{i}]", _depth + 1)

        return task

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
        attachments: Optional[List[Dict[str, Any]]] = None,
        links: Optional[List[Dict[str, Any]]] = None,
        estimated_time: Optional[float] = None,
        actual_time: Optional[float] = None,
        start_time: Optional[str] = None,
        end_time: Optional[str] = None,
        time_entries: Optional[List[Dict[str, Any]]] = None,
        dependencies: Optional[List[str]] = None,
        template: Optional[str] = None,
        recurrence: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Create a task dict with common fields.

        ``priority`` must be one of ``"low"``, ``"medium"``, ``"high"`` if
        provided. ``tags`` are stored as a list of unique strings.
        """
        now = _utc_now_iso()
        task: Dict[str, Any] = {
            "id": str(uuid.uuid4()),
            "title": title,
            "description": description,
            "completed": completed,
            "created_at": now,
            "updated_at": now,
        }
        if due_date:
            task["due_date"] = due_date
        if priority:
            if priority not in VALID_PRIORITIES:
                raise ValueError("priority must be 'low', 'medium' or 'high'")
            task["priority"] = priority
        if tags:
            # Deduplicate while preserving order.
            seen = set()
            task["tags"] = [t for t in tags if not (t in seen or seen.add(t))]
        if attachments:
            task["attachments"] = attachments
        if links:
            task["links"] = links
        if estimated_time is not None:
            task["estimated_time"] = estimated_time
        if actual_time is not None:
            task["actual_time"] = actual_time
        if start_time:
            task["start_time"] = start_time
        if end_time:
            task["end_time"] = end_time
        if time_entries:
            task["time_entries"] = time_entries
        if dependencies:
            task["dependencies"] = dependencies
        if template:
            task["template"] = template
        if recurrence:
            task["recurrence"] = recurrence
        return self._validate_task(task)

    def add_task(
        self,
        title: str,
        description: str,
        due_date: Optional[str] = None,
        completed: bool = False,
        priority: Optional[str] = None,
        tags: Optional[List[str]] = None,
        attachments: Optional[List[Dict[str, Any]]] = None,
        links: Optional[List[Dict[str, Any]]] = None,
        estimated_time: Optional[float] = None,
        actual_time: Optional[float] = None,
        start_time: Optional[str] = None,
        end_time: Optional[str] = None,
        time_entries: Optional[List[Dict[str, Any]]] = None,
        dependencies: Optional[List[str]] = None,
        template: Optional[str] = None,
        recurrence: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Append a new top‑level task and persist it.

        ``due_date`` should be an ISO‑8601 date string (e.g. ``"2026-07-01"``).
        ``priority`` is optional – if supplied it must be ``"low"``, ``"medium"`` or
        ``"high"``. ``tags`` is a list of strings; duplicates are ignored.
        ``attachments``, ``links``, ``time_entries``, ``dependencies``, ``template``
        and ``recurrence`` accept the structured values described in the module
        docstring; ``estimated_time``/``actual_time`` are durations in minutes.
        """
        task = self._build_base_task(
            title, description, due_date, completed, priority, tags,
            attachments=attachments, links=links, estimated_time=estimated_time,
            actual_time=actual_time, start_time=start_time, end_time=end_time,
            time_entries=time_entries, dependencies=dependencies,
            template=template, recurrence=recurrence,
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
        estimated_time: Optional[float] = None,
        actual_time: Optional[float] = None,
    ) -> None:
        """Add a sub‑task to an existing top‑level task.

        ``parent_index`` refers to the index in ``self.tasks``. Sub‑tasks are stored
        under the ``"subtasks"`` key as a list. If the parent does not have a
        ``subtasks`` list yet it is created automatically.
        """
        if not (0 <= parent_index < len(self.tasks)):
            raise IndexError("parent task index out of range")
        subtask = self._build_base_task(
            title, description, due_date, completed, priority, tags,
            estimated_time=estimated_time, actual_time=actual_time,
        )
        parent = self.tasks[parent_index]
        parent.setdefault("subtasks", []).append(subtask)
        parent["updated_at"] = _utc_now_iso()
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
            self.tasks[index]["updated_at"] = _utc_now_iso()
            self._save_tasks()

    # ---------------------------------------------------------------------
    # Lookup / filtering
    # ---------------------------------------------------------------------
    def _iter_all(self, tasks: Optional[List[Dict[str, Any]]] = None):
        """Yield every task including nested subtasks (depth‑first)."""
        for task in tasks if tasks is not None else self.tasks:
            if not isinstance(task, dict):
                continue
            yield task
            yield from self._iter_all(task.get("subtasks") or [])

    def get_task_by_id(self, task_id: str) -> Optional[Dict[str, Any]]:
        """Find a task (or subtask) by its stable ``id``. Returns None if absent."""
        if not task_id:
            return None
        for task in self._iter_all():
            if task.get("id") == task_id:
                return task
        return None

    def filter_tasks(
        self,
        completed: Optional[bool] = None,
        priority: Optional[str] = None,
        tags: Optional[List[str]] = None,
        due_before: Optional[str] = None,
        due_after: Optional[str] = None,
        search_text: Optional[str] = None,
        recurrence: Optional[bool] = None,
    ) -> List[Dict[str, Any]]:
        """Return matching tasks (subtasks included, depth‑first).

        - ``completed`` / ``priority``: exact match.
        - ``tags``: task must carry *at least one* of the given tags.
        - ``due_before`` / ``due_after``: inclusive ISO‑date comparisons.
        - ``search_text``: case‑insensitive substring in title/description/tags.
        - ``recurrence``: True → only recurring tasks, False → only non‑recurring.
        """
        results: List[Dict[str, Any]] = []
        needle = search_text.lower() if search_text else None
        for task in self._iter_all():
            if completed is not None and bool(task.get("completed", False)) != completed:
                continue
            if priority is not None and task.get("priority") != priority:
                continue
            if tags:
                task_tags = set(task.get("tags") or [])
                if not task_tags.intersection(tags):
                    continue
            if due_before or due_after:
                due = task.get("due_date")
                if not due:
                    # Tasks without a due date never match date-range filters.
                    continue
                if due_before and due > due_before:
                    continue
                if due_after and due < due_after:
                    continue
            if needle:
                haystack = " ".join(
                    [
                        str(task.get("title", "")),
                        str(task.get("description", "")),
                        " ".join(task.get("tags") or []),
                    ]
                ).lower()
                if needle not in haystack:
                    continue
            if recurrence is not None:
                has_recurrence = bool(task.get("recurrence"))
                if has_recurrence != recurrence:
                    continue
            results.append(task)
        return results

    # ---------------------------------------------------------------------
    # Additional attribute helpers
    # ---------------------------------------------------------------------
    def set_priority(self, index: int, priority: str) -> None:
        """Set the priority for a task.

        ``priority`` must be ``"low"``, ``"medium"`` or ``"high"``.
        """
        if priority not in VALID_PRIORITIES:
            raise ValueError("priority must be 'low', 'medium' or 'high'")
        if 0 <= index < len(self.tasks):
            self.tasks[index]["priority"] = priority
            self.tasks[index]["updated_at"] = _utc_now_iso()
            self._save_tasks()

    def add_tags(self, index: int, tags: List[str]) -> None:
        """Add tags to a task, deduplicating existing entries."""
        if 0 <= index < len(self.tasks):
            existing = set(self.tasks[index].get("tags", []))
            new_tags = [t for t in tags if t not in existing]
            if new_tags:
                self.tasks[index].setdefault("tags", []).extend(new_tags)
                self.tasks[index]["updated_at"] = _utc_now_iso()
                self._save_tasks()

    def remove_tags(self, index: int, tags: List[str]) -> None:
        """Remove specific tags from a task if they exist."""
        if 0 <= index < len(self.tasks):
            current = self.tasks[index].get("tags", [])
            filtered = [t for t in current if t not in tags]
            if filtered != current:
                self.tasks[index]["tags"] = filtered
                self.tasks[index]["updated_at"] = _utc_now_iso()
                self._save_tasks()

    def add_time_entry(
        self,
        index: int,
        start: Optional[str] = None,
        end: Optional[str] = None,
        note: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Record a work session on the task at *index*.

        ``start``/``end`` default to the current time; pass ISO‑8601 strings to
        record a past session. The entry is validated (start < end).
        """
        if not (0 <= index < len(self.tasks)):
            raise IndexError("task index out of range")
        entry = {
            "start": _normalize_ts(start) if start else _utc_now_iso(),
            "end": _normalize_ts(end) if end else _utc_now_iso(),
        }
        if note:
            entry["note"] = note
        task = self.tasks[index]
        task.setdefault("time_entries", []).append(entry)
        task["updated_at"] = _utc_now_iso()
        # Re‑validate just this task (raises on invalid entries).
        self._validate_task(task, f"tasks[{index}]")
        self._save_tasks()
        return entry

    # ---------------------------------------------------------------------
    # Export
    # ---------------------------------------------------------------------
    def export_tasks(self, fmt: str = "md", output_dir: Optional[Path] = None) -> Path:
        """Export the current task list.

        * ``fmt`` – ``"json"``, ``"csv"``, ``"xml"`` or ``"md"`` (markdown).
        * ``output_dir`` – directory to write the export to; defaults to the
          project ``data`` folder.

        Returns the path of the written file. Complex fields are preserved in
        every format (JSON‑encoded inside flat formats).
        """
        fmt = (fmt or "md").lower()
        out_dir = output_dir or TASKS_FILE.parent
        out_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")

        if fmt == "json":
            out_path = out_dir / f"tasks_export_{timestamp}.json"
            with out_path.open("w", encoding="utf-8") as f:
                json.dump(self.tasks, f, indent=2, ensure_ascii=False)
        elif fmt == "csv":
            out_path = out_dir / f"tasks_export_{timestamp}.csv"
            self._export_csv(out_path)
        elif fmt == "xml":
            out_path = out_dir / f"tasks_export_{timestamp}.xml"
            self._export_xml(out_path)
        elif fmt in ("md", "markdown"):
            out_path = out_dir / f"tasks_export_{timestamp}.md"
            self._export_markdown(out_path)
        else:
            raise ValueError(f"unsupported export format: {fmt!r}")
        return out_path

    # -- CSV ---------------------------------------------------------------
    def _csv_columns(self) -> List[str]:
        return list(SCALAR_FIELDS) + ["tags"] + list(COMPLEX_FIELDS)

    def _task_to_csv_row(self, task: Dict[str, Any]) -> Dict[str, str]:
        row: Dict[str, str] = {}
        for field in SCALAR_FIELDS:
            value = task.get(field)
            row[field] = "" if value is None else str(value)
        row["tags"] = ";".join(task.get("tags") or [])
        for field in COMPLEX_FIELDS:
            value = task.get(field)
            row[field] = "" if value is None else json.dumps(value, ensure_ascii=False)
        return row

    def _export_csv(self, out_path: Path) -> None:
        with out_path.open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=self._csv_columns())
            writer.writeheader()
            for task in self.tasks:
                writer.writerow(self._task_to_csv_row(task))

    def _row_to_task(self, row: Dict[str, Any]) -> Dict[str, Any]:
        task: Dict[str, Any] = {}
        for field in SCALAR_FIELDS:
            raw = (row.get(field) or "").strip()
            if raw == "":
                continue
            if field == "completed":
                task[field] = _parse_bool(raw)
            elif field in ("estimated_time", "actual_time"):
                task[field] = _parse_number(raw)
            elif field in ("created_at", "updated_at", "start_time", "end_time"):
                task[field] = _normalize_ts(raw)
            else:
                task[field] = raw
        tags_raw = (row.get("tags") or "").strip()
        if tags_raw:
            task["tags"] = [t.strip() for t in tags_raw.split(";") if t.strip()]
        for field in COMPLEX_FIELDS:
            raw = (row.get(field) or "").strip()
            if raw:
                task[field] = json.loads(raw)
        return task

    def _import_csv(self, import_path: Path) -> List[Dict[str, Any]]:
        with import_path.open("r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            return [self._row_to_task(row) for row in reader]

    # -- XML -----------------------------------------------------------------
    def _task_to_xml(self, parent: ET.Element, task: Dict[str, Any]) -> None:
        elem = ET.SubElement(parent, "task")
        for field in SCALAR_FIELDS:
            value = task.get(field)
            if value is None:
                continue
            child = ET.SubElement(elem, field)
            child.text = str(value)
        if task.get("tags"):
            child = ET.SubElement(elem, "tags")
            child.text = ";".join(task["tags"])
        for field in COMPLEX_FIELDS:
            if field == "subtasks":
                continue  # written as nested <task> elements below
            value = task.get(field)
            if value is None:
                continue
            child = ET.SubElement(elem, field)
            child.text = json.dumps(value, ensure_ascii=False)
        # Subtasks are nested elements (still round‑trippable).
        subtasks = task.get("subtasks")
        if subtasks:
            sub_elem = ET.SubElement(elem, "subtasks")
            for sub in subtasks:
                self._task_to_xml(sub_elem, sub)

    def _export_xml(self, out_path: Path) -> None:
        root = ET.Element("tasks")
        for task in self.tasks:
            self._task_to_xml(root, task)
        ET.indent(root, space="  ")
        ET.ElementTree(root).write(out_path, encoding="utf-8", xml_declaration=True)

    def _xml_elem_to_value(self, elem: ET.Element) -> Any:
        text = (elem.text or "").strip()
        name = elem.tag
        if name == "completed":
            return _parse_bool(text)
        if name in ("estimated_time", "actual_time"):
            return _parse_number(text)
        if name in ("created_at", "updated_at", "start_time", "end_time"):
            return _normalize_ts(text)
        if name == "tags":
            # Tags are stored as a "; "-joined plain string (not JSON).
            return [t.strip() for t in text.split(";") if t.strip()] if text else None
        if name in COMPLEX_FIELDS:
            return json.loads(text) if text else None
        return text

    def _import_xml(self, import_path: Path) -> List[Dict[str, Any]]:
        # _xml_parse is defusedxml's parser when the package is installed;
        # the stdlib fallback only ever sees files the user selected themselves.
        tree = _xml_parse(str(import_path))  # nosec B314
        root = tree.getroot()
        tasks_container = root if root.tag == "tasks" else root.find("tasks")
        if tasks_container is None:
            raise ValueError("XML file does not contain a <tasks> root element")

        def parse_task(task_elem: ET.Element) -> Dict[str, Any]:
            task: Dict[str, Any] = {}
            for child in task_elem:
                if child.tag == "subtasks":
                    task["subtasks"] = [
                        parse_task(sub) for sub in child if sub.tag == "task"
                    ]
                else:
                    value = self._xml_elem_to_value(child)
                    if value not in (None, ""):
                        task[child.tag] = value
            return task

        return [parse_task(t) for t in tasks_container if t.tag == "task"]

    # -- Markdown -------------------------------------------------------------
    def _export_markdown(self, out_path: Path) -> None:
        with out_path.open("w", encoding="utf-8") as f:
            self._write_markdown_tasks(f, self.tasks, level=2)

    def _write_markdown_tasks(
        self, f: io.TextIOBase, tasks: List[Dict[str, Any]], level: int
    ) -> None:
        hashes = "#" * level
        for i, task in enumerate(tasks, 1):
            title = task.get("title", "")
            f.write(f"{hashes} Task {i}: {title}\n\n")
            fields: List[str] = []
            if task.get("id"):
                fields.append(f"- **ID:** {task['id']}")
            if task.get("description"):
                fields.append(f"- **Description:** {task['description']}")
            fields.append(f"- **Completed:** {'yes' if task.get('completed') else 'no'}")
            for field in ("created_at", "updated_at", "due_date", "priority",
                          "estimated_time", "actual_time", "start_time", "end_time",
                          "template"):
                if task.get(field) not in (None, ""):
                    fields.append(f"- **{field.replace('_', ' ').title()}:** {task[field]}")
            if task.get("tags"):
                fields.append(f"- **Tags:** {', '.join(task['tags'])}")
            f.write("\n".join(fields) + "\n\n")
            # Complex fields as JSON blocks so they survive the round‑trip.
            # (``subtasks`` are written as nested headings below instead.)
            for field in COMPLEX_FIELDS:
                if field == "subtasks":
                    continue
                value = task.get(field)
                if value:
                    f.write(f"**{field.replace('_', ' ').title()}**\n\n")
                    f.write("```json\n")
                    f.write(json.dumps(value, indent=2, ensure_ascii=False))
                    f.write("\n```\n\n")
            subtasks = task.get("subtasks")
            if subtasks:
                f.write(f"{hashes}# Subtasks\n\n")
                self._write_markdown_tasks(f, subtasks, level + 2)
            f.write("---\n\n")

    def _import_markdown(self, import_path: Path) -> List[Dict[str, Any]]:
        """Parse the enhanced markdown format (and legacy ``## title`` files).

        Enhanced files use ``## Task N: title`` headings for top‑level tasks and
        deeper headings (``####``/``######`` …) for nested subtasks; complex
        fields appear as ``**Label**`` followed by a ```` ```json ```` block.
        Legacy files (``## title`` + free text) are also understood.
        """
        content = import_path.read_text(encoding="utf-8")
        lines = content.splitlines()

        tasks: List[Dict[str, Any]] = []
        # Chain of open tasks: [[heading_level, task], …]. Empty at top level.
        stack: List[List[Any]] = []
        current: Optional[Dict[str, Any]] = None
        current_key: Optional[str] = None  # key awaiting a ```json block
        in_json = False
        json_buf: List[str] = []
        legacy_mode = False  # file uses the old "## title / description" format

        def open_task(level: int, title: str) -> Dict[str, Any]:
            """Create a task, attach it under its parent and make it current."""
            nonlocal current
            task: Dict[str, Any] = {"title": title, "description": ""}
            if level <= 2 or not stack:
                tasks.append(task)
            else:
                stack[-1][1].setdefault("subtasks", []).append(task)
            stack.append([level, task])
            current = task
            return task

        i = 0
        while i < len(lines):
            line = lines[i]
            stripped = line.strip()

            if in_json:
                if stripped.startswith("```"):
                    in_json = False
                    if current is not None and current_key:
                        try:
                            current[current_key] = json.loads("\n".join(json_buf))
                        except json.JSONDecodeError as exc:
                            raise ValueError(
                                f"invalid JSON block for '{current_key}': {exc}"
                            ) from exc
                    current_key = None
                    json_buf = []
                else:
                    json_buf.append(line)
                i += 1
                continue

            if stripped.startswith("```json"):
                # A complex-field block: its key comes from the preceding label.
                in_json = True
                json_buf = []
                i += 1
                continue

            heading = re.match(r"^(#+)\s*(.*)$", stripped)
            if heading:
                level = len(heading.group(1))
                text = heading.group(2).strip()
                if level <= 2:
                    # Top‑level task – end any open subtask chain.
                    stack.clear()
                    m = re.match(r"^Task\s+\d+\s*:\s*(.*)$", text)
                    if m:
                        legacy_mode = False
                        open_task(level, m.group(1).strip())
                    else:
                        legacy_mode = True
                        open_task(level, text)
                else:
                    if text.lower() == "subtasks":
                        # Section marker written by the exporter – ignore it.
                        i += 1
                        continue
                    title = re.sub(
                        r"^(?:Task\s+\d+|Subtask\s+[\d.]+)\s*:\s*", "", text
                    ).strip()
                    if not title:
                        current = None
                        i += 1
                        continue
                    while stack and stack[-1][0] >= level:
                        stack.pop()
                    if not stack and not tasks:
                        # A subtask before any task – skip it.
                        i += 1
                        continue
                    open_task(level, title)
                i += 1
                continue

            if current is None:
                i += 1
                continue

            # "**Attachments**" style label preceding a ```json block.
            label = re.match(r"^\*\*(.+?)\*\*\s*$", stripped)
            if label:
                current_key = label.group(1).strip().lower().replace(" ", "_")
                i += 1
                continue

            field_match = re.match(r"^-\s*\*\*(.+?):\*\*\s*(.*)$", stripped)
            if field_match:
                key = field_match.group(1).strip().lower().replace(" ", "_")
                value = field_match.group(2).strip()
                if key == "description":
                    current["description"] = value
                elif key == "completed":
                    current["completed"] = _parse_bool(value)
                elif key == "tags":
                    current["tags"] = [t.strip() for t in value.split(",") if t.strip()]
                elif key in ("estimated_time", "actual_time"):
                    current[key] = _parse_number(value)
                elif key in ("created_at", "updated_at", "start_time", "end_time"):
                    current[key] = _normalize_ts(value)
                elif key in ("priority", "due_date", "template", "id"):
                    current[key] = value
                i += 1
                continue

            if legacy_mode and stripped and not stripped.startswith("---"):
                # Legacy format: free text belongs to the description.
                current["description"] = (current.get("description", "") + line + "\n")

            i += 1

        # Drop empty placeholder descriptions (recursively).
        def clean(task: Dict[str, Any]) -> None:
            if isinstance(task.get("description"), str):
                task["description"] = task["description"].strip()
                if not task["description"]:
                    task.pop("description", None)
            for sub in task.get("subtasks") or []:
                clean(sub)

        for task in tasks:
            clean(task)
        return tasks

    # ---------------------------------------------------------------------
    # Import
    # ---------------------------------------------------------------------
    def import_tasks(self, import_path: Path) -> None:
        """Import tasks from a file, replacing the current list.

        The format is chosen by file extension: ``.json``, ``.csv``, ``.xml``
        or ``.md``/``.markdown``. Every imported task is validated; on the
        first invalid entry a ``ValueError`` is raised and nothing is changed.
        """
        import_path = Path(import_path)
        if not import_path.is_file():
            raise FileNotFoundError(f"Import file not found: {import_path}")

        suffix = import_path.suffix.lower()
        if suffix == ".json":
            with import_path.open("r", encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data, list):
                raise ValueError("Import file must contain a JSON list of tasks")
            tasks = data
        elif suffix == ".csv":
            tasks = self._import_csv(import_path)
        elif suffix == ".xml":
            tasks = self._import_xml(import_path)
        elif suffix in (".md", ".markdown"):
            tasks = self._import_markdown(import_path)
        else:
            raise ValueError(f"unsupported import format: {suffix!r} "
                             "(expected .json, .csv, .xml or .md)")

        # Validate everything before touching the current list.
        for i, entry in enumerate(tasks):
            self._validate_task(entry, f"tasks[{i}]")
        self.tasks = tasks
        self._ensure_ids()
        self._save_tasks()
