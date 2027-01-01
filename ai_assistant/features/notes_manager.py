"""Notes manager – enhanced JSON-backed note storage with search, tagging, and update capabilities."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

NOTES_FILE = Path(__file__).resolve().parents[2] / "data" / "notes.json"


class NotesManager:
    """Enhanced note manager with support for tagging, searching, updating, and organizing notes."""

    def __init__(self) -> None:
        NOTES_FILE.parent.mkdir(parents=True, exist_ok=True)
        self.notes: List[Dict[str, Any]] = self._load()

    def _load(self) -> List[Dict[str, Any]]:
        if NOTES_FILE.is_file():
            try:
                with NOTES_FILE.open("r", encoding="utf-8") as f:
                    data = json.load(f)
                    if isinstance(data, list):
                        return data
            except Exception:
                pass
        return []

    def _save(self) -> None:
        with NOTES_FILE.open("w", encoding="utf-8") as f:
            json.dump(self.notes, f, indent=2, ensure_ascii=False)

    def add_note(self, title: str, content: str = "", tags: Optional[List[str]] = None) -> None:
        """Add a new note with optional tags.

        Args:
            title: The note title
            content: The note content (optional)
            tags: List of tags for categorization (optional)
        """
        note = {
            "title": title.strip(),
            "content": content.strip(),
            "tags": tags or [],
            "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
            "updated_at": None  # Will be set when note is updated
        }
        self.notes.append(note)
        self._save()

    def list_notes(self) -> List[Dict[str, Any]]:
        return list(self.notes)

    def delete_note(self, index: int) -> bool:
        if 0 <= index < len(self.notes):
            del self.notes[index]
            self._save()
            return True
        return False

    def get_note(self, index: int) -> Optional[Dict[str, Any]]:
        if 0 <= index < len(self.notes):
            return self.notes[index]
        return None

    def update_note(self, index: int, title: Optional[str] = None,
                   content: Optional[str] = None,
                   tags: Optional[List[str]] = None) -> bool:
        """Update an existing note with new values.

        Args:
            index: Index of the note to update
            title: New title (if None, keeps existing)
            content: New content (if None, keeps existing)
            tags: New tags list (if None, keeps existing)

        Returns:
            True if note was updated, False if index is invalid
        """
        if not (0 <= index < len(self.notes)):
            return False

        note = self.notes[index]

        if title is not None:
            note["title"] = title.strip()
        if content is not None:
            note["content"] = content.strip()
        if tags is not None:
            note["tags"] = tags

        note["updated_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
        self._save()
        return True

    def search_notes(self, query: str, search_in: List[str] = None) -> List[Dict[str, Any]]:
        """Search notes by text in title, content, or tags.

        Args:
            query: Search string (case-insensitive)
            search_in: List of fields to search in ('title', 'content', 'tags')
                      If None, searches in all fields

        Returns:
            List of notes matching the search query
        """
        if not query:
            return list(self.notes)

        if search_in is None:
            search_in = ['title', 'content', 'tags']

        query_lower = query.lower()
        results = []

        for note in self.notes:
            match = False
            for field in search_in:
                if field == 'title' and query_lower in note.get('title', '').lower():
                    match = True
                    break
                elif field == 'content' and query_lower in note.get('content', '').lower():
                    match = True
                    break
                elif field == 'tags':
                    tags = note.get('tags', [])
                    if any(query_lower in tag.lower() for tag in tags):
                        match = True
                        break

            if match:
                results.append(note)

        return results
