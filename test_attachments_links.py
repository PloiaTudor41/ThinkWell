import sys
sys.path.insert(0, r'C:\Users\Ploia Tudor\OneDrive\Desktop\Proiecte\ThinkWell')

from ai_assistant.features.task_manager import TaskManager  # Fixed import

# Create a task manager
tm = TaskManager()

# Clear any existing tasks
tm.clear_all()

# Add a task with attachments and links
task_id = 0  # Since we're adding the first task, its index will be 0
tm.add_task(
    title="Test task with attachments and links",
    description="This task tests attachments and links functionality",
    attachments=[
        {"name": "document.pdf", "path": "/path/to/document.pdf", "type": "pdf"},
        {"name": "image.png", "path": "/path/to/image.png", "type": "image"}
    ],
    links=[
        {"url": "https://example.com", "description": "Example website", "type": "reference"},
        {"url": "https://github.com/user/repo", "description": "GitHub repository", "type": "code"}
    ]
)

# Add a subtask with attachments and links
tm.add_subtask(
    parent_index=task_id,
    title="Subtask with attachments",
    description="A subtask that also has attachments",
    attachments=[
        {"name": "subtask.txt", "path": "/path/to/subtask.txt", "type": "text"}
    ],
    links=[
        {"url": "https://subtask.example.com", "description": "Subtask link", "type": "reference"}
    ]
)

# Retrieve tasks and verify
tasks = tm.list_tasks()
print(f"Number of tasks: {len(tasks)}")
print(f"First task: {tasks[0]}")

# Check that attachments and links are present
assert "attachments" in tasks[0]
assert "links" in tasks[0]
assert len(tasks[0]["attachments"]) == 2
assert len(tasks[0]["links"]) == 2
print("Attachments and links in main task: OK")

if tasks[0].get("subtasks"):
    subtask = tasks[0]["subtasks"][0]
    print(f"First subtask: {subtask}")
    assert "attachments" in subtask
    assert "links" in subtask
    assert len(subtask["attachments"]) == 1
    assert len(subtask["links"]) == 1
    print("Attachments and links in subtask: OK")

# Save and reload to ensure persistence
tm2 = TaskManager()
tasks2 = tm2.list_tasks()
print(f"After reload, number of tasks: {len(tasks2)}")
print(f"First task after reload: {tasks2[0]}")

assert "attachments" in tasks2[0]
assert "links" in tasks2[0]
assert len(tasks2[0]["attachments"]) == 2
assert len(tasks2[0]["links"]) == 2
print("Attachments and links persist correctly: OK")

if tasks2[0].get("subtasks"):
    subtask2 = tasks2[0]["subtasks"][0]
    assert "attachments" in subtask2
    assert "links" in subtask2
    assert len(subtask2["attachments"]) == 1
    assert len(subtask2["links"]) == 1
    print("Attachments and links in subtree persist correctly: OK")

print("All tests passed!")