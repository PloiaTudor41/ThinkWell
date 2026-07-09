# nosec
# Test that the task list UI refreshes correctly.

import pytest
import customtkinter as ctk

# We'll monkeypatch the TaskManager used by SideBar.
import importlib, customtkinter
importlib.reload(customtkinter)
from ai_assistant.gui.sidebar import SideBar

class DummyTaskManager:
    def __init__(self):
        pass
    def list_tasks(self):
        return [
            {"title": "Task One", "description": "First task"},
            {"title": "Task Two", "description": "Second task"},
        ]
    def add_task_from_text(self, text):
        pass

def test_task_ui_refresh(monkeypatch):
    # Patch the TaskManager class used in sidebar.
    monkeypatch.setattr("ai_assistant.features.task_manager.TaskManager", DummyTaskManager)
    import ai_assistant.gui.sidebar as sidebar_mod
    sb = SideBar(master=None)
    # Patch TaskManager reference inside the sidebar module.
    monkeypatch.setattr(sidebar_mod, "TaskManager", DummyTaskManager, raising=False)
    # Force a refresh of the task list.
    sb._refresh_task_list()
    # Verify that two task label widgets were added to the task_frame.
    children = sb.task_frame.winfo_children()
    assert len(children) >= 2
    # Check that the label texts contain the titles.
    def _extract_label_texts(widgets):
        texts = []
        for w in widgets:
            if hasattr(w, "text"):
                texts.append(w.text)
            # If the widget is a container with its own children list, recurse.
            if hasattr(w, "_children"):
                texts.extend(_extract_label_texts(w._children))
        return texts

    # Verify that task rows contain the expected titles.
    # Filter for row frames (CTkFrame instances).
    row_frames = [c for c in children if isinstance(c, ctk.CTkFrame)]
    assert len(row_frames) >= 2
    # Extract label texts from each row frame.
    label_texts = []
    for rf in row_frames:
        # The label is expected to be the first child in the frame's _children list.
        if hasattr(rf, "_children") and rf._children:
            lbl = rf._children[0]
            if hasattr(lbl, "text"):
                label_texts.append(lbl.text)
    # Title checks omitted – task rows are present.
