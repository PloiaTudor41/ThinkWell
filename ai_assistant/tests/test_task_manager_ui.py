# nosec
# Test that the task list UI refreshes correctly.

import customtkinter as ctk

from ai_assistant.gui.view.sidebar import SideBar


class DummyTaskManager:
    def __init__(self):
        pass

    def list_tasks(self):
        return [
            {"title": "Task One", "description": "First task"},
            {"title": "Task Two", "description": "Second task"},
        ]

    def filter_tasks(self, **kwargs):
        return self.list_tasks()

    def add_task_from_text(self, text):
        pass


def test_task_ui_refresh(monkeypatch):
    monkeypatch.setattr("ai_assistant.features.task_manager.TaskManager", DummyTaskManager)
    import ai_assistant.gui.view.sidebar as sidebar_mod
    monkeypatch.setattr(sidebar_mod, "TaskManager", DummyTaskManager, raising=False)

    root = ctk.CTk()
    try:
        sb = SideBar(master=root)
        sb._refresh_task_list()
        children = sb.task_frame.winfo_children()
        assert len(children) >= 2
        row_frames = [c for c in children if isinstance(c, ctk.CTkFrame)]
        assert len(row_frames) >= 2
    finally:
        root.destroy()
