"""Task templates for the ThinkWell task manager.

This module provides predefined task templates that users can use as starting
points for creating new tasks. Templates include common task types with
pre-filled attributes like priority, tags, and recurrence patterns.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any


@dataclass
class TaskTemplate:
    """A template for creating new tasks.

    Attributes:
        name: Unique identifier for the template
        title: Default task title
        description: Default task description
        priority: Default priority level (low, medium, high)
        tags: Default tags to apply
        recurrence: Default recurrence pattern
    """
    name: str
    title: str
    description: str = ""
    priority: Optional[str] = None
    tags: List[str] = field(default_factory=list)
    recurrence: Optional[Dict[str, Any]] = None


# Predefined task templates
_TEMPLATES: dict[str, TaskTemplate] = {
    "meeting_prep": TaskTemplate(
        name="meeting_prep",
        title="Prepare for meeting",
        description="Review agenda, prepare materials, and prepare talking points",
        priority="high",
        tags=["meeting", "preparation"],
        recurrence=None
    ),
    "weekly_review": TaskTemplate(
        name="weekly_review",
        title="Weekly review",
        description="Review accomplishments, update goals, plan for next week",
        priority="medium",
        tags=["review", "planning", "weekly"],
        recurrence={
            "frequency": "weekly",
            "interval": 1
        }
    ),
    "daily_standup": TaskTemplate(
        name="daily_standup",
        title="Daily standup",
        description="Quick update on progress, plans, and blockers",
        priority="medium",
        tags=["meeting", "daily", "standup"],
        recurrence={
            "frequency": "daily",
            "interval": 1
        }
    ),
    "bug_fix": TaskTemplate(
        name="bug_fix",
        title="Fix bug",
        description="Reproduce issue, identify root cause, implement fix, and test",
        priority="high",
        tags=["development", "bug", "fix"],
        recurrence=None
    ),
    "feature_request": TaskTemplate(
        name="feature_request",
        title="Implement feature",
        description="Gather requirements, design solution, implement, test, and document",
        priority="medium",
        tags=["development", "feature", "implementation"],
        recurrence=None
    ),
    "code_review": TaskTemplate(
        name="code_review",
        title="Review code",
        description="Review code for correctness, style, and best practices",
        priority="medium",
        tags=["development", "review", "code"],
        recurrence=None
    ),
    "learning": TaskTemplate(
        name="learning",
        title="Learn new skill/topic",
        description="Study, practice, and apply new knowledge or skills",
        priority="low",
        tags=["learning", "education", "skill"],
        recurrence=None
    ),
    "exercise": TaskTemplate(
        name="exercise",
        title="Exercise",
        description="Physical activity for health and fitness",
        priority="low",
        tags=["health", "fitness", "exercise"],
        recurrence={
            "frequency": "daily",
            "interval": 1
        }
    )
}


def get_template(name: str) -> Optional[TaskTemplate]:
    """Get a template by name.

    Args:
        name: Name of the template to retrieve

    Returns:
        The template if found, None otherwise
    """
    return _TEMPLATES.get(name)


def template_names() -> list[str]:
    """Get a sorted list of all template names.

    Returns:
        Sorted list of template names
    """
    return sorted(_TEMPLATES.keys())