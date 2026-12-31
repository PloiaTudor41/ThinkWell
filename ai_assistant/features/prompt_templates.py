"""Prompt template definitions for the AI assistant.

Each template provides a user-message prefix and an optional system instruction
that shapes how the model responds. Templates can be applied once (default) or
kept active across multiple messages when sticky mode is enabled.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from .custom_template_manager import CustomTemplateManager


@dataclass(frozen=True)
class PromptTemplate:
    name: str
    prefix: str
    system: str = ""


# Built-in templates remain unchanged
PROMPT_TEMPLATES: Dict[str, PromptTemplate] = {
    "Summarize": PromptTemplate(
        name="Summarize",
        prefix="Summarize the following text concisely, preserving key points:\n",
        system="You are a concise summarizer. Provide clear, well-structured summaries.",
    ),
    "Explain": PromptTemplate(
        name="Explain",
        prefix="Explain the concept described below in clear, accessible language:\n",
        system="You are a patient teacher. Break down complex ideas into understandable steps.",
    ),
    "Generate Code": PromptTemplate(
        name="Generate Code",
        prefix="Generate clean, well-commented Python code for the following description:\n",
        system="You are an expert Python developer. Write production-quality code with brief explanations.",
    ),
    "Translate": PromptTemplate(
        name="Translate",
        prefix="Translate the following text to English (or specify target language in your message):\n",
        system="You are a professional translator. Preserve meaning, tone, and nuance.",
    ),
    "Brainstorm": PromptTemplate(
        name="Brainstorm",
        prefix="Brainstorm creative ideas for the following topic or problem:\n",
        system="You are a creative collaborator. Offer diverse, actionable ideas in a numbered list.",
    ),
}

# Backwards-compatible alias
_PROMPT_TEMPLATES = PROMPT_TEMPLATES

_custom_template_manager: Optional["CustomTemplateManager"] = None


def _get_custom_template_manager() -> "CustomTemplateManager":
    """Lazy-load to avoid circular import with custom_template_manager."""
    global _custom_template_manager
    if _custom_template_manager is None:
        from .custom_template_manager import CustomTemplateManager

        _custom_template_manager = CustomTemplateManager()
    return _custom_template_manager


def get_template(name: str) -> Optional[PromptTemplate]:
    """Return the template for *name*, or ``None`` if not found.

    Checks both built-in and custom templates.
    """
    return _get_custom_template_manager().get_all_templates().get(name)


def template_names() -> list[str]:
    """Return sorted template names for UI dropdowns.

    Includes both built-in and custom templates.
    """
    return sorted(_get_custom_template_manager().get_all_templates().keys())
