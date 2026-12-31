# ThinkWell Prompt Template Enhancements Design
## Date: 2026-08-09

## Problem Statement
Users want to improve the usability of prompt templates in ThinkWell, specifically:
1. Applying templates to messages (making the process more intuitive and visible)
2. Managing templates (creating, editing, deleting, organizing custom templates)

## Current Implementation
- Templates are defined in `ai_assistant/features/prompt_templates.py` as hardcoded PromptTemplate objects
- Applied via sidebar dropdown with sticky toggle option
- Visual indication in chat panel shows active template status
- Template prefix is prepended to user message, system instruction passed to AI client

## Proposed Approaches

### Approach 1: Enhanced Application Experience (Minimal Changes)
**Focus:** Improve the visibility and feedback of applying existing templates without changing management.

**Changes:**
1. **Enhanced Visual Feedback:**
   - Change input field placeholder when template is armed (e.g., "Message ThinkWell [Summarize Template]")
   - Subtle background color change to input field when template active
   - Improve template indicator in sidebar to be more prominent

2. **Keyboard Shortcuts:**
   - Alt+1, Alt+2, etc. for quick template application
   - Ctrl+T to focus template dropdown
   - Enter to apply selected template

3. **Template Preview:**
   - Show tooltip with full template prefix and system instruction when hovering over template in dropdown
   - Optional preview pane showing what the formatted message will look like

4. **Application Improvements:**
   - Prevent applying empty templates
   - Better handling of multi-line template prefixes
   - Clear visual distinction between sticky and non-sticky templates

**Pros:**
- Low risk, minimal code changes
- Improves immediate usability
- No changes to template storage mechanism
- Can be implemented quickly

**Cons:**
- Doesn't address template management needs
- Users still cannot create custom templates

### Approach 2: Basic Template Management (Medium Changes)
**Focus:** Add ability to create and manage custom templates while keeping core application similar.

**Changes:**
1. **Template Management UI:**
   - "Manage Templates" button in sidebar opening a modal dialog
   - Dialog shows list of templates (built-in and custom)
   - Add/Edit/Delete functions for custom templates
   - Built-in templates marked as non-editable (but viewable)

2. **Template Definition:**
   - Simple form: Name, Prefix (multi-line text), System Instruction (optional multi-line)
   - Validation to prevent empty names/prefixes
   - Preview of how template will be applied

3. **Storage:**
   - Custom templates stored in JSON file in `data/custom_templates.json`
   - Merged with built-in templates at runtime
   - Backup/restore capability

4. **Application Experience:**
   - Include Approach 1 enhancements
   - Recently used templates shown at top of dropdown
   - Template usage statistics (optional)

**Pros:**
- Addresses both application and basic management needs
- Custom templates enable personalization
- Reasonable implementation complexity
- Backward compatible with existing templates

**Cons:**
- Requires file I/O for template storage
- Need to handle template validation and edge cases
- Built-in templates still require code changes to modify

### Approach 3: Comprehensive Template System (Major Changes)
**Focus:** Full-featured template system with categorization, sharing, and advanced management.

**Changes:**
1. **Advanced Template Management:**
   - Template categories/groups (e.g., "Writing", "Coding", "Analysis")
   - Template favorites/star system
   - Usage-based sorting in dropdown
   - Template search and filtering

2. **Rich Template Editor:**
   - Syntax highlighting for prefix/instruction fields
   - Template variables (e.g., `{text}` for user content insertion)
   - Conditional logic in templates (advanced)
   - Template validation and testing

3. **Sharing & Sync:**
   - Export/import individual templates or template packs
   - Template repository (community sharing - optional)
   - Sync across devices (via cloud - optional)

4. **Template Chaining/Macros:**
   - Ability to call other templates from within templates
   - Template parameters/arguments
   - Nested template application

5. **Storage & Backend:**
   - Database-backed template storage (extend existing DB or new table)
   - Template versioning
   - Audit trail for template changes
   - Performance optimization for large template sets

6. **Application Experience:**
   - All enhancements from Approaches 1 & 2
   - Template suggestions based on message content
   - AI-assisted template creation
   - Template analytics (usage frequency, effectiveness)

**Pros:**
- Most powerful and flexible solution
- Enables advanced workflows and personalization
- Potential for community features
- Addresses both current and future needs

**Cons:**
- Highest implementation complexity
- Significant changes to existing architecture
- Potential performance considerations
- Longer development time
- Risk of over-engineering for simple use cases

## Recommended Approach
Given the user's focus on improving usability without changing core functionality, and considering the Ultracode mode is now off (standard opt-in applies), I recommend **Approach 2: Basic Template Management** as it:

1. Addresses both stated needs (applying and managing templates)
2. Provides meaningful improvement without over-engineering
3. Maintains backward compatibility
4. Is achievable within reasonable development time
5. Provides foundation for future enhancements if needed

## Implementation Plan for Approach 2

### Phase 1: Foundation
1. Create custom template storage mechanism (JSON file)
2. Modify template loading to merge built-in + custom templates
3. Basic validation and error handling

### Phase 2: Management UI
1. Create template management dialog
2. Implement add/edit/delete functionality for custom templates
3. UI for viewing built-in templates (read-only)

### Phase 3: Enhanced Application
1. Implement visual feedback enhancements
2. Add keyboard shortcuts
3. Template preview tooltips
4. Recently used template sorting

### Phase 4: Polish
1. Export/import functionality
2. Template validation improvements
3. Documentation and tooltips
4. Testing and bug fixing

## Open Questions
1. Should users be able to modify/delete built-in templates (with reset option)?
2. How should template name conflicts be handled (built-in vs custom)?
3. Should there be a limit on number of custom templates?
4. Should we implement template usage tracking for sorting?
5. What validation rules should apply to template prefixes/instructions?

## Success Metrics
- Users can create and use custom templates without code changes
- Template application process feels more visible and responsive
- No regression in existing template functionality
- Positive user feedback on template management usability