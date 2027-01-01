import sys
import re

def replace_function(content, func_name, new_func):
    # Pattern to match the function definition and its body until the next function or end of class
    # We use a simple approach: find the start of the function and then find the end by looking for a line that starts with '    def ' or the end of the class (indentation level)
    # But note: the function might be indented by 4 spaces (since it's inside a class).
    # We'll assume the function is defined with exactly 4 spaces at the beginning of the line.
    pattern = rf'(^    def {func_name}\\([^ ]*?\n^    \)\n.*?)(?=^    def |\Z)'
    # However, the above regex is complex and might not work due to the nested brackets.
    # Instead, we can split the file by lines and process.

    lines = content.splitlines(keepends=True)
    in_function = False
    function_start = None
    brace_count = 0
    for i, line in enumerate(lines):
        if line.rstrip().startswith(f'def {func_name}('):
            function_start = i
            in_function = True
            # We'll reset brace count for the function definition line
            # Count the parentheses in the function signature
            # But note: the function signature might span multiple lines.
            # We'll just look for the end of the function by indentation.
            continue
        if in_function:
            # Check if we are still in the function by indentation
            # If the line is empty or contains only whitespace, we continue.
            # If the line starts with 4 spaces (or a tab) and is not a new function, we are still in the function.
            # But note: the function body might have lines with less than 4 spaces (like in a string) but we ignore.
            # We'll use a simple heuristic: if the line starts with 4 spaces and is not the start of another function, we are in the function.
            # However, the function ends when we see a line that starts with 4 spaces and then 'def ' (next function) or when the indentation drops to 0 (end of class).
            if line.startswith('    def '):
                # We have reached the next function
                break
            if not line.startswith('    ') and line.strip() != '':
                # We have left the function body (indentation less than 4 spaces and not empty)
                break
    else:
        i = len(lines)

    # Now we have the function from function_start to i (exclusive)
    # Replace that slice with the new function lines
    new_lines = new_func.splitlines(keepends=True)
    # Ensure the new function ends with a newline
    if new_lines and not new_lines[-1].endswith('\n'):
        new_lines[-1] += '\n'

    # Replace the lines
    lines[function_start:i] = new_lines
    return ''.join(lines)

def main():
    file_path = r'C:\Users\Ploia Tudor\OneDrive\Desktop\Proiecte\ThinkWell\ai_assistant\features\task_manager.py'
    with open(file_path, 'r') as f:
        content = f.read()

    # Define the new functions
    new_add_task = '''    def add_task(
        self,
        title: str,
        description: str,
        due_date: Optional[str] = None,
        completed: bool = False,
        priority: Optional[str] = None,
        tags: Optional[List[str]] = None,
        recurrence: Optional[Dict[str, Any]] = None,
        dependencies: Optional[List[str]] = None,
        estimated_time: Optional[int] = None,
        actual_time: Optional[int] = None,
        start_time: Optional[str] = None,
        end_time: Optional[str] = None,
        time_entries: Optional[List[Dict[str, Any]]] = None,
        attachments: Optional[List[Dict[str, Any]]] = None,
        links: Optional[List[Dict[str, Any]]] = None,
    ) -> None:
        """Append a new top‑level task and persist it.

        ``due_date`` should be an ISO‑8601 date string (e.g. ``"2026-07-01"``).
        ``priority`` is optional – if supplied it must be ``"low"``, ``"medium"`` or
        ``"high"``.
        ``tags`` is a list of strings; duplicates are ignored.
        ``recurrence`` is an optional dictionary defining the recurrence pattern.
        ``dependencies`` is an optional list of task indices this task depends on.
        ``estimated_time`` is the estimated time to complete the task in minutes.
        ``actual_time`` is the actual time spent on the task in minutes.
        ``start_time`` and ``end_time`` are ISO timestamps for when work started/ended.
        ``time_entries`` is a list of time entry objects with start/end times and descriptions.
        ``attachments`` is an optional list of attachment objects (each with name, path, type, etc.).
        ``links`` is an optional list of link objects (each with url, description, type, etc.).
        """
        task = self._build_base_task(
            title, description, due_date, completed, priority, tags, recurrence, dependencies,
            estimated_time, actual_time, start_time, end_time, time_entries, attachments, links
        )
        self._validate_task(task)
        self.tasks.append(task)
        self._save_tasks()
'''

    new_add_subtask = '''    def add_subtask(
        self,
        parent_index: int,
        title: str,
        description: str,
        due_date: Optional[str] = None,
        completed: bool = False,
        priority: Optional[str] = None,
        tags: Optional[List[str]] = None,
        recurrence: Optional[Dict[str, Any]] = None,
        dependencies: Optional[List[str]] = None,
        estimated_time: Optional[int] = None,
        actual_time: Optional[int] = None,
        start_time: Optional[str] = None,
        end_time: Optional[str] = None,
        time_entries: Optional[List[Dict[str, Any]]] = None,
        attachments: Optional[List[Dict[str, Any]]] = None,
        links: Optional[List[Dict[str, Any]]] = None,
    ) -> None:
        """Add a sub‑task to an existing top‑level task.

        ``parent_index`` refers to the index in ``self.tasks``. Sub‑tasks are stored
        under the ``"subtasks"`` key as a list. If the parent does not have a
        ``subtasks`` list yet it is created automatically.

        ``due_date`` should be an ISO‑8601 date string (e.g. ``"2026-07-01"``).
        ``priority`` is optional – if supplied it must be ``"low"``, ``"medium"`` or
        ``"high"``.
        ``tags`` is a list of strings; duplicates are ignored.
        ``recurrence`` is an optional dictionary defining the recurrence pattern.
        ``dependencies`` is an optional list of task indices this task depends on.
        ``estimated_time`` is the estimated time to complete the task in minutes.
        ``actual_time`` is the actual time spent on the task in minutes.
        ``start_time`` and ``end_time`` are ISO timestamps for when work started/ended.
        ``time_entries`` is a list of time entry objects with start/end times and descriptions.
        ``attachments`` is an optional list of attachment objects (each with name, path, type, etc.).
        ``links`` is an optional list of link objects (each with url, description, type, etc.).
        """
        if not (0 <= parent_index < len(self.tasks)):
            raise IndexError("parent task index out of range")
        subtask = self._build_base_task(
            title, description, due_date, completed, priority, tags, recurrence, dependencies,
            estimated_time, actual_time, start_time, end_time, time_entries, attachments, links
        )
        self._validate_task(subtask)
        parent = self.tasks[parent_index]
        parent.setdefault("subtasks", []).append(subtask)
        self._save_tasks()
'''

    # Replace the functions
    content = replace_function(content, 'add_task', new_add_task)
    content = replace_function(content, 'add_subtask', new_add_subtask)

    with open(file_path, 'w') as f:
        f.write(content)

if __name__ == '__main__':
    main()