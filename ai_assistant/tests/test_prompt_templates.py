"""Tests for prompt template imports and lookup helpers."""

def test_prompt_templates_import_without_circular_dependency():
    """Modules must import cleanly (no circular ImportError)."""
    from ai_assistant.features.prompt_templates import (
        PromptTemplate,
        PROMPT_TEMPLATES,
        get_template,
        template_names,
    )
    from ai_assistant.features.custom_template_manager import CustomTemplateManager

    assert "Summarize" in PROMPT_TEMPLATES
    assert isinstance(PROMPT_TEMPLATES["Summarize"], PromptTemplate)
    assert get_template("Summarize") is not None
    assert "Summarize" in template_names()
    assert isinstance(CustomTemplateManager().get_all_templates()["Summarize"], PromptTemplate)
