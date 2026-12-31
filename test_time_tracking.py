import sys
sys.path.insert(0, r'C:\Users\Ploia Tudor\OneDrive\Desktop\Proiecte\ThinkWell')

from ai_assistant.features.task_manager import TaskManager
from datetime import datetime, timedelta

# Create a task manager
tm = TaskManager()

# Clear any existing tasks
tm.clear_all()

# Add a task with time tracking fields
tm.add_task(
    title="Test task",
    description="This is a test task",
    estimated_time=60,
    actual_time=30,
    start_time=datetime.utcnow().isoformat() + "Z",
    end_time=(datetime.utcnow() + timedelta(minutes=30)).isoformat() + "Z",
    time_entries=[
        {
            "start": (datetime.utcnow() - timedelta(minutes=30)).isoformat() + "Z",
            "end": datetime.utcnow().isoformat() + "Z",
            "description": "Worked on the task"
        }
    ]
)

# Add a subtask with time tracking
tm.add_subtask(
    parent_index=0,
    title="Subtask",
    description="A subtask",
    estimated_time=30,
    actual_time=15
)

# List tasks
tasks = tm.list_tasks()
print(f"Number of tasks: {len(tasks)}")
print(f"First task: {tasks[0]}")
if tasks[0].get('subtasks'):
    print(f"First subtask: {tasks[0]['subtasks'][0]}")

# Save and reload to ensure persistence
tm2 = TaskManager()
tasks2 = tm2.list_tasks()
print(f"After reload, number of tasks: {len(tasks2)}")
print(f"First task after reload: {tasks2[0]}")
if tasks2[0].get('subtasks'):
    print(f"First subtask after reload: {tasks2[0]['subtasks'][0]}")