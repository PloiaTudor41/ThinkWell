file_path = r"C:\Users\Ploia Tudor\OneDrive\Desktop\Proiecte\ThinkWell\ai_assistant\features\task_manager.py"

with open(file_path, 'r') as f:
    lines = f.readlines()

# We want to replace lines 345 to 370 (0-indexed) because line numbers in the error are 1-indexed.
# Let's convert: line 346 in 1-indexed is index 345 in 0-indexed.
# Line 371 in 1-indexed is index 370 in 0-indexed.
# We want to replace from index 345 to 370 inclusive.

# But let's double-check by looking at the lines around that range.
# We'll print the lines with numbers to be sure.

for i, line in enumerate(lines[340:380], start=341):
    print(f"{i:3}: {line.rstrip()}")

# Now, we know the exact lines to replace are 346-371 (1-indexed) -> indices 345-370.

# We'll create the new lines.
new_lines = [
    "        # Validate links if present\n",
    "        if \"links\" in task and task[\"links\"] is not None:\n",
    "            if not isinstance(task[\"links\"], list):\n",
    "                raise ValueError(\"Field 'links' must be a list if present\")\n",
    "            for i, link in enumerate(task[\"links\"]):\n",
    "                if not isinstance(link, dict):\n",
    "                    raise ValueError(f\"Link at index {i} must be a dictionary\")\n",
    "                if \"url\" not in link or not isinstance(link[\"url\"], str):\n",
    "                    raise ValueError(f\"Link at index {i} must have a 'url' string field\")\n",
    "                # Optional: validate URL format\n",
    "\n",
    "    def add_task(\n",
    "        self,\n",
    "        title: str,\n",
    "        description: str,\n",
    "        due_date: Optional[str] = None,\n",
    "        completed: bool = False,\n",
    "        priority: Optional[str] = None,\n",
    "        tags: Optional[List[str]] = None,\n",
    "        recurrence: Optional[Dict[str, Any]] = None,\n",
    "        dependencies: Optional[List[str]] = None,\n",
    "        estimated_time: Optional[int] = None,\n",
    "        actual_time: Optional[int] = None,\n",
    "        start_time: Optional[str] = None,\n",
    "        end_time: Optional[str] = None,\n",
    "        time_entries: Optional[List[Dict[str, Any]]] = None,\n",
    "        attachments: Optional[List[Dict[str, Any]]] = None,\n",
    "        links: Optional[List[Dict[str, Any]]] = None,\n",
    "    ) -> None:\n"
]

# Now, replace the old lines with the new ones.
# We are removing lines 345 to 370 (inclusive) and inserting the new lines at position 345.
del lines[345:371]  # because the end index in slicing is exclusive, so 371 is up to but not including 371 -> we remove 345 to 370.
lines[345:345] = new_lines  # insert the new lines at position 345

# Write back
with open(file_path, 'w') as f:
    f.writelines(lines)

print("File updated successfully.")