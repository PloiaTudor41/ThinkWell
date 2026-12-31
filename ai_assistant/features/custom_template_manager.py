"""Custom template storage and management for ThinkWell AI Assistant.

Handles loading, saving, and merging of custom prompt templates with built-in ones.
"""

import json
from pathlib import Path
from typing import Any, List, Dict, Optional
from .prompt_templates import PromptTemplate, PROMPT_TEMPLATES

# Path to the custom templates JSON file
CUSTOM_TEMPLATES_FILE = Path(__file__).resolve().parents[1] / "data" / "custom_templates.json"


class CustomTemplateManager:
    """Manages custom prompt templates stored in a JSON file."""

    def __init__(self):
        """Initialize the template manager and ensure data directory exists."""
        self._ensure_data_dir()

    def _ensure_data_dir(self) -> None:
        """Create the data directory if it doesn't exist."""
        CUSTOM_TEMPLATES_FILE.parent.mkdir(parents=True, exist_ok=True)

    def load_custom_templates(self) -> List[Dict[str, str]]:
        """Load custom templates from the JSON file.

        Returns:
            List of template dictionaries, each with 'name', 'prefix', and optional 'system' keys.
            Returns an empty list if the file doesn't exist or contains invalid data.
        """
        if not CUSTOM_TEMPLATES_FILE.is_file():
            return []
        try:
            with CUSTOM_TEMPLATES_FILE.open("r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    # Validate each template has required fields
                    valid_templates = []
                    for template in data:
                        if isinstance(template, dict) and "name" in template and "prefix" in template:
                            valid_templates.append(template)
                    return valid_templates
        except (json.JSONDecodeError, OSError):
            # If file is corrupted or unreadable, start fresh
            pass
        return []

    def save_custom_templates(self, templates: List[Dict[str, Any]]) -> None:
        """Save custom templates to the JSON file.

        Args:
            templates: List of template dictionaries to save.
        """
        with CUSTOM_TEMPLATES_FILE.open("w", encoding="utf-8") as f:
            json.dump(templates, f, indent=2, ensure_ascii=False)

    def increment_template_usage(self, template_name: str) -> None:
        """Increment usage count for a template.

        Args:
            template_name: The name of the template to increment usage for.
        """
        if not template_name:
            return
        templates = self.load_custom_templates()
        for template in templates:
            if template.get("name") == template_name:
                template["usage_count"] = template.get("usage_count", 0) + 1
                break
        self.save_custom_templates(templates)

    def get_templates_sorted_by_usage(self) -> List[Dict[str, Any]]:
        """Get custom templates sorted by usage count (descending).

        Returns:
            List of template dictionaries sorted by usage count.
        """
        templates = self.load_custom_templates()
        return sorted(templates, key=lambda x: x.get("usage_count", 0), reverse=True)

    def get_all_templates(self) -> Dict[str, PromptTemplate]:
        """Get all templates (built-in and custom) merged together.

        Custom templates override built-in ones if they share the same name.

        Returns:
            Dictionary mapping template names to PromptTemplate objects.
        """
        # Start with built-in templates
        all_templates = dict(PROMPT_TEMPLATES)

        # Add custom templates, overriding built-ins with same name
        custom_templates = self.load_custom_templates()
        for template_dict in custom_templates:
            name = template_dict["name"]
            prefix = template_dict["prefix"]
            system = template_dict.get("system", "")
            all_templates[name] = PromptTemplate(name=name, prefix=prefix, system=system)

        return all_templates