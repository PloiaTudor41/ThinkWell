def find_function_bounds(lines, func_name):
    """Find the start and end line indices of a function in a list of lines.
    Assumes the function is defined with exactly 4 spaces of indentation (inside a class).
    Returns (start, end) where start is the index of the def line, and end is the index of the first line after the function.
    """
    in_func = False
    start = None
    for i, line in enumerate(lines):
        if line.startswith('    def ' + func_name + '('):
            start = i
            in_func = True
            continue
        if in_func:
            # If we encounter a line that is not indented by 4 spaces (or is a new function at same indent level)
            # and is not empty, then we have left the function.
            # However, we must be careful with blank lines and comments.
            # We'll consider that the function ends when we see a line that starts with '    def ' (next function)
            # or when the indentation level drops to 0 (end of class) or to 4 spaces but not part of the function (unlikely).
            stripped = line.lstrip()
            if stripped.startswith('def ') and line.startswith('    def '):
                # Next function at same indent level
                break
            if not line.startswith('    ') and line.strip() != '':
                # We have exited the indentation block
                break
    else:
        # If we reached the end of the file
        i = len(lines)
    return start, i

def replace_function_in_file(file_path, func_name, new_func_text):
    with open(file_path, 'r') as f:
        lines = f.readlines()

    start, end = find_function_bounds(lines, func_name)
    if start is None:
        raise ValueError(f"Function {func_name} not found")

    # Insert the new function lines
    new_lines = new_func_text.splitlines(keepends=True)
    # Ensure the new function ends with a newline
    if new_lines and not new_lines[-1].endswith('\n'):
        new_lines[-1] += '\n'

    # Replace the old function with the new one
    lines[start:end] = new_lines

    with open(file_path, 'w') as f:
        f.writelines(lines)

if __name__ == '__main__':
    file_path = r"C:\Users\Ploia Tudor\OneDrive\Desktop\Proiecte\ThinkWell\ai_assistant\features\task_manager.py"

    new_add_task = """    def add_task(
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
        \"\"\"Append a new top‑level task and persist it.

        ``due_date`` should be an ISO‑8601 date string (e.g. ``\"2026-07-01\"\").
        ``priority`` is optional – if supplied it must be ``\"low\"``, ``\"medium\"`` or
        ``\"high\"``.
        ``tags`` is a list of strings; duplicates are ignored.
        ``recurrence`` is an optional dictionary defining the recurrence pattern.
        ``dependencies`` is an optional list of task indices this task depends on.
        ``estimated_time`` is the estimated time to complete the task in minutes.
        ``actual_time`` is the actual time spent on the task in minutes.
        ``start_time`` and ``end_time`` are ISO timestamps for when work started/ended.
        ``time_entries`` is a list of time entry objects with start/end times and descriptions.
        ``attachments`` is an optional list of attachment objects (each with name, path, type, etc.).
        ``links`` is an optional list of link objects (each with url, description, type, etc.).
        \"\"\"
        task = self._build_base_task(
            title, description, due_date, completed, priority, tags, recurrence, dependencies,
            estimated_time, actual_time, start_time, end_time, time_entries, attachments, links
        )
        self._validate_task(task)
        self.tasks.append(task)
        self._save_tasks()
"""

    new_add_subtask = """    def add_subtask(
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
        \"\"\"Add a sub‑task to an existing top‑level task.

        ``parent_index`` refers to the index in ``self.tasks``. Sub‑tasks are stored
        under the ``\"subtasks\"`` key as a list. If the parent does not have a
        ``subtasks`` list yet it is created automatically.

        ``due_date`` should be an ISO‑8601 date string (e.g. ``\"2026-07-01\"\").
        ``priority`` is optional – if supplied it must be ``\"low\"``, ``\"medium\"`` or
        ``\"high\"``.
        ``tags`` is a list of strings; duplicates are ignored.
        ``recurrence`` is an optional dictionary defining the recurrence pattern.
        ``dependencies`` is an optional list of task indices this task depends on.
        ``estimated_time`` is the estimated time to complete the task in minutes.
        ``actual_time`` is the actual time spent on the task in minutes.
        ``start_time`` and ``end_time`` are ISO timestamps for when work started/ended.
        ``time_entries`` is a list of time entry objects with start/end times and descriptions.
        ``attachments`` is an optional list of attachment objects (each with name, path, type, etc.).
        ``links`` is an optional list of link objects (each with url, description, type, etc.).
        \"\"\"
        if not (0 <= parent_index < len(self.tasks)):
            raise IndexError(\"parent task index out of range\")
        subtask = self._build_base_task(
            title, description, due_date, completed, priority, tags, recurrence, dependencies,
            estimated_time, actual_time, start_time, end_time, time_entries, attachments, links
        )
        self._validate_task(subtask)
        parent = self.tasks[parent_index]
        parent.setdefault(\"subtasks\", []).append(subtask)
        self._save_tasks()
"""

    replace_function_in_file(file_path, 'add_task', new_add_task)
    replace_function_in_file(file_path, 'add_subtask', new_add_subtask)
    print("Functions replaced successfully.")