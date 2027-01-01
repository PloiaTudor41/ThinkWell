"""Tests for the enhanced TaskManager.

Covers task ids, ``get_task_by_id``, ``filter_tasks``, validation rules,
time entries, and JSON/CSV/XML/Markdown export→import round‑trips.

All tests run against the temporary data directory set up by ``conftest``.
"""

import json
from pathlib import Path

import pytest

from ai_assistant.features.task_manager import TaskManager


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _complex_task(**overrides):
    """Build a task dict exercising every extended field."""
    task = {
        "title": "Write report",
        "description": "Quarterly summary with charts",
        "completed": False,
        "due_date": "2026-07-15",
        "priority": "high",
        "tags": ["work", "q3"],
        "attachments": [
            {"name": "chart.png", "path": "/tmp/chart.png", "type": "image/png", "size": 2048},
        ],
        "links": [
            {"url": "https://example.com/report", "description": "Source doc"},
        ],
        "time_entries": [
            {"start": "2026-07-01T09:00:00Z", "end": "2026-07-01T10:30:00Z", "note": "drafting"},
        ],
        "estimated_time": 120,
        "actual_time": 90,
        "start_time": "2026-07-01T09:00:00Z",
        "end_time": "2026-07-01T11:00:00Z",
        "dependencies": ["task-abc-123"],
        "template": "Report template",
        "recurrence": {"interval": "monthly"},
    }
    task.update(overrides)
    return task


def _make_manager():
    return TaskManager()


# ---------------------------------------------------------------------------
# Ids and lookup
# ---------------------------------------------------------------------------

def test_new_tasks_have_unique_ids():
    tm = _make_manager()
    tm.add_task("One", "desc")
    tm.add_task("Two", "desc")
    ids = [t["id"] for t in tm.list_tasks()]
    assert all(ids), "every task must have an id"
    assert len(set(ids)) == 2


def test_legacy_tasks_get_ids_on_load():
    tm = _make_manager()
    # Simulate a legacy file without ids.
    tm.tasks = [{"title": "Old task", "description": ""}]
    tm._save_tasks()
    tm2 = TaskManager()
    assert tm2.tasks[0].get("id")


def test_get_task_by_id_including_subtasks():
    tm = _make_manager()
    tm.add_task("Parent", "desc")
    tm.add_subtask(0, "Child", "sub desc")
    parent_id = tm.tasks[0]["id"]
    child_id = tm.tasks[0]["subtasks"][0]["id"]

    assert tm.get_task_by_id(parent_id) is not None
    assert tm.get_task_by_id(parent_id)["title"] == "Parent"
    assert tm.get_task_by_id(child_id)["title"] == "Child"
    assert tm.get_task_by_id("does-not-exist") is None
    assert tm.get_task_by_id("") is None


# ---------------------------------------------------------------------------
# Filtering
# ---------------------------------------------------------------------------

def test_filter_by_priority_and_completed():
    tm = _make_manager()
    tm.add_task("High", "d", priority="high")
    tm.add_task("Low done", "d", priority="low", completed=True)
    tm.add_task("Med", "d", priority="medium")

    assert [t["title"] for t in tm.filter_tasks(priority="high")] == ["High"]
    assert [t["title"] for t in tm.filter_tasks(completed=True)] == ["Low done"]
    assert [t["title"] for t in tm.filter_tasks(completed=False)] == ["High", "Med"]


def test_filter_by_tags_search_and_recurrence():
    tm = _make_manager()
    tm.add_task("Buy milk", "groceries", tags=["errand"])
    tm.add_task("Daily standup", "", tags=["work"], recurrence={"interval": "daily"})
    tm.add_task("Sprint planning", "plan the work", tags=["work"])

    assert [t["title"] for t in tm.filter_tasks(tags=["errand"])] == ["Buy milk"]
    # Tag filter matches tasks carrying *any* of the given tags.
    assert [t["title"] for t in tm.filter_tasks(tags=["work", "errand"])] == [
        "Buy milk", "Daily standup", "Sprint planning",
    ]
    assert [t["title"] for t in tm.filter_tasks(search_text="SPRINT")] == ["Sprint planning"]
    assert [t["title"] for t in tm.filter_tasks(recurrence=True)] == ["Daily standup"]
    assert len(tm.filter_tasks(recurrence=False)) == 2


def test_filter_by_due_date_range():
    tm = _make_manager()
    tm.add_task("Early", "d", due_date="2026-01-10")
    tm.add_task("Mid", "d", due_date="2026-06-15")
    tm.add_task("Late", "d", due_date="2026-12-01")
    tm.add_task("No date", "d")

    titles = [t["title"] for t in tm.filter_tasks(due_after="2026-06-01")]
    assert set(titles) == {"Mid", "Late"}  # tasks without a due date are excluded
    titles = [t["title"] for t in tm.filter_tasks(due_before="2026-06-30")]
    assert set(titles) == {"Early", "Mid"}
    titles = [t["title"] for t in tm.filter_tasks(due_after="2026-06-15", due_before="2026-06-15")]
    assert titles == ["Mid"]  # inclusive


def test_filter_includes_subtasks():
    tm = _make_manager()
    tm.add_task("Parent", "d", priority="low")
    tm.add_subtask(0, "Urgent child", "d", priority="high")
    assert [t["title"] for t in tm.filter_tasks(priority="high")] == ["Urgent child"]


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------

def test_validation_requires_title():
    tm = _make_manager()
    with pytest.raises(ValueError):
        tm.add_task("", "no title")
    with pytest.raises(ValueError):
        tm.add_task("   ", "blank title")


def test_validation_rejects_bad_priority():
    tm = _make_manager()
    with pytest.raises(ValueError):
        tm.add_task("T", "d", priority="urgent")


def test_validation_attachments_need_name_and_path():
    tm = _make_manager()
    with pytest.raises(ValueError):
        tm.add_task("T", "d", attachments=[{"path": "/x"}])  # no name
    with pytest.raises(ValueError):
        tm.add_task("T", "d", attachments=[{"name": "f"}])  # no path


def test_validation_links_need_http_url():
    tm = _make_manager()
    with pytest.raises(ValueError):
        tm.add_task("T", "d", links=[{"url": "example.com"}])  # no scheme
    with pytest.raises(ValueError):
        tm.add_task("T", "d", links=[{"url": "ftp://x.com"}])
    # A valid link is accepted.
    tm.add_task("T", "d", links=[{"url": "https://ok.example.com"}])


def test_validation_time_entry_order():
    tm = _make_manager()
    with pytest.raises(ValueError):
        tm.add_task(
            "T", "d",
            time_entries=[{"start": "2026-07-01T10:00:00Z", "end": "2026-07-01T09:00:00Z"}],
        )
    with pytest.raises(ValueError):
        tm.add_task("T", "d", start_time="2026-07-01T10:00:00Z", end_time="2026-07-01T09:00:00Z")


def test_validation_recurrence_interval():
    tm = _make_manager()
    with pytest.raises(ValueError):
        tm.add_task("T", "d", recurrence={"interval": "hourly"})
    tm.add_task("T", "d", recurrence={"interval": "weekly"})


def test_validation_recursive_subtasks():
    tm = _make_manager()
    with pytest.raises(ValueError):
        tm._validate_task({"title": "P", "subtasks": [{"title": ""}]})


def test_timestamps_normalized_to_z():
    tm = _make_manager()
    tm.add_task(
        "T", "d",
        start_time="2026-07-01T09:00:00",  # naive
        end_time="2026-07-01T11:00:00+02:00",  # explicit offset
    )
    task = tm.tasks[0]
    assert task["start_time"].endswith("Z")
    assert task["end_time"].endswith("Z")
    # +02:00 offset → 09:00Z
    assert task["end_time"] == "2026-07-01T09:00:00Z"


# ---------------------------------------------------------------------------
# Time entries
# ---------------------------------------------------------------------------

def test_add_time_entry_appends_and_persists():
    tm = _make_manager()
    tm.add_task("T", "d")
    entry = tm.add_time_entry(0, start="2026-07-01T09:00:00Z", end="2026-07-01T09:30:00Z", note="kickoff")
    assert entry["start"] == "2026-07-01T09:00:00Z"
    assert tm.tasks[0]["time_entries"][0]["note"] == "kickoff"

    tm2 = TaskManager()
    assert tm2.tasks[0]["time_entries"][0]["end"] == "2026-07-01T09:30:00Z"


def test_add_time_entry_rejects_bad_range():
    tm = _make_manager()
    tm.add_task("T", "d")
    with pytest.raises(ValueError):
        tm.add_time_entry(0, start="2026-07-01T10:00:00Z", end="2026-07-01T09:00:00Z")


# ---------------------------------------------------------------------------
# Export / import round‑trips (all formats)
# ---------------------------------------------------------------------------

FORMATS = ["json", "csv", "xml", "md"]


@pytest.mark.parametrize("fmt", FORMATS)
def test_round_trip_preserves_all_fields(tmp_path, fmt):
    tm = _make_manager()
    tm.add_task(
        title="Write report",
        description="Quarterly summary with charts",
        due_date="2026-07-15",
        priority="high",
        tags=["work", "q3"],
        attachments=[{"name": "chart.png", "path": "/tmp/chart.png", "type": "image/png", "size": 2048}],
        links=[{"url": "https://example.com/report", "description": "Source doc"}],
        time_entries=[{"start": "2026-07-01T09:00:00Z", "end": "2026-07-01T10:30:00Z", "note": "drafting"}],
        estimated_time=120,
        actual_time=90,
        start_time="2026-07-01T09:00:00Z",
        end_time="2026-07-01T11:00:00Z",
        dependencies=["task-abc-123"],
        template="Report template",
        recurrence={"interval": "monthly"},
    )
    tm.add_subtask(0, "Draft section 1", "first draft", priority="low", tags=["draft"])

    export_path = tm.export_tasks(fmt=fmt, output_dir=tmp_path)
    assert export_path.is_file()

    tm2 = TaskManager()
    tm2.import_tasks(export_path)

    assert len(tm2.tasks) == 1
    original = tm.tasks[0]
    imported = tm2.tasks[0]

    # Scalar fields.
    assert imported["title"] == original["title"]
    assert imported["description"] == original["description"]
    assert imported["due_date"] == original["due_date"]
    assert imported["priority"] == original["priority"]
    assert imported["tags"] == original["tags"]
    assert imported["estimated_time"] == 120
    assert imported["actual_time"] == 90
    assert imported["start_time"] == original["start_time"]
    assert imported["end_time"] == original["end_time"]
    assert imported["template"] == original["template"]
    assert imported["recurrence"] == {"interval": "monthly"}
    assert imported["dependencies"] == ["task-abc-123"]

    # Complex fields.
    assert imported["attachments"] == original["attachments"]
    assert imported["links"] == original["links"]
    assert imported["time_entries"] == original["time_entries"]

    # Subtasks.
    assert len(imported["subtasks"]) == 1
    sub = imported["subtasks"][0]
    assert sub["title"] == "Draft section 1"
    assert sub["priority"] == "low"
    assert sub["tags"] == ["draft"]


@pytest.mark.parametrize("fmt", FORMATS)
def test_round_trip_empty_list(tmp_path, fmt):
    tm = _make_manager()
    export_path = tm.export_tasks(fmt=fmt, output_dir=tmp_path)
    tm2 = TaskManager()
    tm2.import_tasks(export_path)
    assert tm2.tasks == []


def test_export_unsupported_format(tmp_path):
    tm = _make_manager()
    with pytest.raises(ValueError):
        tm.export_tasks(fmt="pdf", output_dir=tmp_path)


def test_import_unsupported_extension(tmp_path):
    bad = tmp_path / "tasks.txt"
    bad.write_text("hello", encoding="utf-8")
    tm = _make_manager()
    with pytest.raises(ValueError):
        tm.import_tasks(bad)


def test_import_missing_file():
    tm = _make_manager()
    with pytest.raises(FileNotFoundError):
        tm.import_tasks(Path("/nonexistent/tasks.json"))


def test_import_invalid_task_leaves_state_untouched(tmp_path):
    tm = _make_manager()
    tm.add_task("Keep me", "d")
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps([{"title": "Valid"}, {"description": "no title"}]), encoding="utf-8")
    with pytest.raises(ValueError):
        tm.import_tasks(bad)
    # Original list unchanged.
    assert [t["title"] for t in tm.list_tasks()] == ["Keep me"]


def test_import_legacy_markdown(tmp_path):
    """Old ``## title`` + free‑text markdown files still import."""
    md = tmp_path / "legacy.md"
    md.write_text(
        "## First task\nSome description here\n\n## Second task\nOther text\n",
        encoding="utf-8",
    )
    tm = _make_manager()
    tm.import_tasks(md)
    assert [t["title"] for t in tm.tasks] == ["First task", "Second task"]
    assert "Some description here" in tm.tasks[0]["description"]


def test_add_task_from_text_still_works():
    tm = _make_manager()
    tm.add_task_from_text("Buy groceries\nMilk, eggs and bread")
    task = tm.tasks[0]
    assert task["title"] == "Buy groceries"
    assert "Milk" in task["description"]
    assert task["id"]
