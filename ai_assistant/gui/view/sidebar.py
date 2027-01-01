"""SideBar UI component (view layer).

Provides quick settings for the ThinkWell AI Assistant:
- Theme toggle (Light / Dark) that updates the CustomTkinter appearance.
- Model selector dropdown that lets the user choose between available LLM models.
- Various utility buttons (clipboard paste, prompt templates, search, file attachment, etc.).

The class is pure UI; all business logic (settings persistence, model changes
is delegated to services or the controller.
"""

import customtkinter as ctk
# Attempt to import CTkTooltip; provide a no‑op fallback if unavailable.
try:
    from customtkinter import CTkTooltip  # type: ignore
except Exception:
    class CTkTooltip:  # noqa: D401
        """Fallback dummy tooltip – does nothing on unsupported versions."""
        def __init__(self, *args, **kwargs):
            pass

from .pomodoro_window import open_pomodoro_window
from .template_manager_dialog import TemplateManagerDialog
from typing import Callable, Optional, List, Dict, Any
from ai_assistant.features.custom_template_manager import CustomTemplateManager
from ai_assistant.features.task_manager import TaskManager
from ai_assistant.features.voice_assistant import listen_and_transcribe
from ai_assistant.features.prompt_templates import get_template, template_names
from ai_assistant.features.web_search import WebSearchFeature
from ai_assistant.features.notes_manager import NotesManager
from ai_assistant.features.reminder_system import reminder_manager
from ai_assistant.config import ANTHROPIC_MODEL
from ai_assistant.services.file_dialog import open_file
import tkinter as tk

from ai_assistant.services.settings_service import SettingsService
from ai_assistant.database.database import Database
# removed ThemeEditorDialog import
from ai_assistant.gui.view.analytics_panel import AnalyticsPanel
from ..themes import (
    CORNER_RADIUS,
    DARK_LINES,
    DARK_SURFACE,
    DARK_TEXT_MUTED,
    LIGHT_LINES,
    LIGHT_SURFACE,
    LIGHT_TEXT_MUTED,
)
import os
from datetime import datetime

# A small helper to map display names to model identifiers.
import os
MODEL_MAP = {
    "Gemini": os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
}


class SideBar(ctk.CTkFrame):
    """Compact sidebar with theme and model controls.

    The sidebar registers a callback with the ``ChatPanel`` so that model changes
    propagate to the active ``AIClient`` instance.
    """

    def __init__(self, master: ctk.CTk, width: int = 200, **kwargs):
        super().__init__(master, width=width, corner_radius=CORNER_RADIUS, **kwargs)
        self.configure(
            fg_color=[LIGHT_SURFACE, DARK_SURFACE],
            border_color=[LIGHT_LINES, DARK_LINES],
            border_width=1,
        )
        self._chat_panel: Optional[object] = None
        self.template_manager = CustomTemplateManager()
        self._build_ui()
        # Load persisted UI preferences.
        self._load_persisted_settings()
        self._refresh_task_list()
        self._poll_reminders()

    def _load_persisted_settings(self):
        """Apply saved appearance mode, model selection, and custom theme on startup."""
        try:
            db = Database()
            settings = SettingsService(db)
            # Appearance mode.
            mode = settings.get("appearance_mode")
            if mode == "dark":
                self.theme_switch.select()
            else:
                self.theme_switch.deselect()
            # Apply the appropriate theme palette.
            from ..theme_manager import apply_theme
            apply_theme(mode if mode in ("dark", "light") else "light")
            # Model selection.
            model_id = settings.get("selected_model")
            if model_id:
                for name, mid in MODEL_MAP.items():
                    if mid == model_id:
                        self.model_var.set(name)
                        break
            # Accent colour – preserve the current palette while overriding only the accent.
            # Accent colour is stored but not applied here; we rely on the built‑in palettes.
            accent = settings.get("accent_color")
            # No custom theme file is loaded – CustomTkinter will use its default dark/light theme.

            # TTS toggle state.
            tts_enabled = settings.get("tts_enabled", "0")
            if tts_enabled == "1":
                self.tts_checkbox.select()
            else:
                self.tts_checkbox.deselect()
        except Exception as e:
            print(f"Failed to load persisted UI settings: {e}")

    def _build_ui(self):
        # Title label.
        title = ctk.CTkFrame(self, fg_color="transparent", corner_radius=0)
        title.pack(fill="x", padx=14, pady=(14, 8))
        ctk.CTkLabel(
            title,
            text="Controls",
            font=ctk.CTkFont(size=15, weight="bold"),
            anchor="w",
        ).pack(fill="x")
        ctk.CTkLabel(
            title,
            text="Workspace preferences",
            font=ctk.CTkFont(size=11),
            text_color=[LIGHT_TEXT_MUTED, DARK_TEXT_MUTED],
            anchor="w",
        ).pack(fill="x", pady=(1, 0))

        # Theme toggle.
        self.theme_switch = ctk.CTkSwitch(self, text="Dark Mode", command=self._toggle_theme)
        self.theme_switch.select() if ctk.get_appearance_mode() == "dark" else self.theme_switch.deselect()
        self.theme_switch.pack(fill="x", padx=14, pady=(6, 8))

        # Model selector dropdown.
        ctk.CTkLabel(
            self,
            text="MODEL",
            anchor="w",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=[LIGHT_TEXT_MUTED, DARK_TEXT_MUTED],
        ).pack(fill="x", padx=14, pady=(12, 4))
        self.model_var = ctk.StringVar(value=list(MODEL_MAP.keys())[0])
        self.model_dropdown = ctk.CTkOptionMenu(self, values=list(MODEL_MAP.keys()), variable=self.model_var, command=self._model_changed)
        self.model_dropdown.pack(fill="x", padx=12, pady=4)

        # Placeholder for additional actions.
        self.clear_btn = ctk.CTkButton(self, text="Clear Conversation", command=self._clear_conversation)
        self.clear_btn.pack(fill="x", padx=12, pady=(24, 8))

        # Clipboard → Paste & Send
        self.clipboard_btn = ctk.CTkButton(self, text="Paste from Clipboard", command=self._paste_clipboard)
        self.clipboard_btn.pack(fill="x", padx=12, pady=(4, 8))

        # Prompt Templates
        ctk.CTkLabel(
            self,
            text="PROMPT TEMPLATE",
            anchor="w",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=[LIGHT_TEXT_MUTED, DARK_TEXT_MUTED],
        ).pack(fill="x", padx=14)
        self.prompt_var = ctk.StringVar(value="None")
        template_options = ["None"] + template_names()
        self.prompt_dropdown = ctk.CTkOptionMenu(
            self, values=template_options, variable=self.prompt_var, command=self._prompt_selected
        )
        self.prompt_dropdown.pack(fill="x", padx=12, pady=(4, 2))
        self.template_sticky_switch = ctk.CTkSwitch(
            self, text="Keep template active", command=self._toggle_template_sticky
        )
        self.template_sticky_switch.pack(fill="x", padx=12, pady=(0, 8))
        self.manage_templates_btn = ctk.CTkButton(self, text="Manage Templates", command=self._manage_templates)
        self.manage_templates_btn.pack(fill="x", padx=12, pady=(0, 8))

        # Web Search
        ctk.CTkLabel(
            self,
            text="WEB SEARCH",
            anchor="w",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=[LIGHT_TEXT_MUTED, DARK_TEXT_MUTED],
        ).pack(fill="x", padx=14)
        self.web_search_entry = ctk.CTkEntry(self, placeholder_text="Search query…")
        self.web_search_entry.pack(fill="x", padx=12, pady=(4, 4))
        self.web_search_btn = ctk.CTkButton(self, text="Search Web", command=self._web_search)
        self.web_search_btn.pack(fill="x", padx=12, pady=(0, 8))

        # Task Filters
        ctk.CTkLabel(
            self,
            text="TASK FILTERS",
            anchor="w",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=[LIGHT_TEXT_MUTED, DARK_TEXT_MUTED],
        ).pack(fill="x", padx=14)

        # Filter by completion status
        self.filter_completed_var = ctk.StringVar(value="all")
        self.filter_completed_dropdown = ctk.CTkOptionMenu(
            self,
            values=["all", "active", "completed"],
            variable=self.filter_completed_var,
            command=self._apply_task_filters
        )
        self.filter_completed_dropdown.pack(fill="x", padx=12, pady=(4, 2))

        # Filter by priority
        self.filter_priority_var = ctk.StringVar(value="all")
        self.filter_priority_dropdown = ctk.CTkOptionMenu(
            self,
            values=["all", "low", "medium", "high"],
            variable=self.filter_priority_var,
            command=self._apply_task_filters
        )
        self.filter_priority_dropdown.pack(fill="x", padx=12, pady=(4, 2))

        # Search tasks
        self.task_search_entry = ctk.CTkEntry(self, placeholder_text="Search tasks…")
        self.task_search_entry.pack(fill="x", padx=12, pady=(4, 4))
        self.task_search_btn = ctk.CTkButton(self, text="Search Tasks", command=self._apply_task_filters)
        self.task_search_btn.pack(fill="x", padx=12, pady=(0, 8))

        # Filter by recurrence
        self.filter_recurrence_var = ctk.StringVar(value="all")
        self.filter_recurrence_dropdown = ctk.CTkOptionMenu(
            self,
            values=["all", "recurring", "non-recurring"],
            variable=self.filter_recurrence_var,
            command=self._apply_task_filters
        )
        self.filter_recurrence_dropdown.pack(fill="x", padx=12, pady=(4, 2))

        # Search Conversation
        ctk.CTkLabel(
            self,
            text="SEARCH MESSAGES",
            anchor="w",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=[LIGHT_TEXT_MUTED, DARK_TEXT_MUTED],
        ).pack(fill="x", padx=14)
        self.search_entry = ctk.CTkEntry(self, placeholder_text="Enter keyword…")
        self.search_entry.pack(fill="x", padx=12, pady=(4, 4))
        self.search_btn = ctk.CTkButton(self, text="Search", command=self._search_conversation)
        self.search_btn.pack(fill="x", padx=12, pady=(0, 8))

        # File Attachment (uses unified file_dialog)
        self.attach_btn = ctk.CTkButton(self, text="Attach File", command=self._attach_file)
        self.attach_btn.pack(fill="x", padx=12, pady=(4, 8))

        # Custom theme UI removed – colors now applied globally

        # Voice Input – push‑to‑talk button
        self.voice_btn = ctk.CTkButton(self, text="Voice Input")
        self.voice_btn.pack(fill="x", padx=12, pady=(4, 8))
        self.voice_status_label = ctk.CTkLabel(self, text="", fg_color="transparent")
        self.voice_status_label.pack(fill="x", padx=12)
        self.voice_btn.bind("<ButtonPress-1>", self._voice_pressed)
        self.voice_btn.bind("<ButtonRelease-1>", self._voice_released)
        self.voice_btn._config = {"state": self.voice_btn.cget("state")}

        # Voice language selector
        ctk.CTkLabel(
            self,
            text="VOICE LANGUAGE",
            anchor="w",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=[LIGHT_TEXT_MUTED, DARK_TEXT_MUTED],
        ).pack(fill="x", padx=14)
        self.voice_lang_var = ctk.StringVar(value="en-US")
        self.voice_lang_dropdown = ctk.CTkOptionMenu(self, values=["en-US", "es-ES", "de-DE", "fr-FR", "zh-CN"], variable=self.voice_lang_var)
        self.voice_lang_dropdown.pack(fill="x", padx=12, pady=(2, 8))
        # TTS playback toggle
        self.tts_checkbox = ctk.CTkSwitch(self, text="Play assistant replies", command=self._toggle_tts)
        self.tts_checkbox.pack(fill="x", padx=12, pady=(4, 8))
        try:
            import speech_recognition  # noqa: F401
        except ImportError:
            self.voice_btn.configure(state="disabled")
            self.voice_btn._config = {"state": "disabled"}

        # Notes
        self.note_btn = ctk.CTkButton(self, text="Quick Note", command=self._add_note)
        self.note_btn.pack(fill="x", padx=12, pady=(4, 8))

        # Reminders
        self.reminder_btn = ctk.CTkButton(self, text="Add Reminder", command=self._add_reminder)
        self.reminder_btn.pack(fill="x", padx=12, pady=(4, 8))
        self.reminder_status = ctk.CTkLabel(self, text="", fg_color="transparent", font=ctk.CTkFont(size=11))
        self.reminder_status.pack(fill="x", padx=12, pady=(0, 4))

        # Reminder list label
        ctk.CTkLabel(
            self,
            text="REMINDERS",
            anchor="w",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=[LIGHT_TEXT_MUTED, DARK_TEXT_MUTED],
        ).pack(fill="x", padx=14, pady=(12, 4))

        self.reminder_frame = ctk.CTkScrollableFrame(self)
        self.reminder_frame.pack(fill="both", expand=True, padx=12, pady=(4, 8))

        # Create Task from Last Assistant Message
        self.task_btn = ctk.CTkButton(self, text="Create Task from Last", command=self._create_task)
        self.task_btn.pack(fill="x", padx=12, pady=(4, 8))
        self.task_frame = ctk.CTkScrollableFrame(self)
        self.task_frame.pack(fill="both", expand=True, padx=12, pady=(4, 8))

        # Telemetry Display
        self.telemetry_label = ctk.CTkLabel(self, text="Telemetry:")
        self.telemetry_label.pack(fill="x", padx=12, pady=(12, 4))
        self.msg_count_label = ctk.CTkLabel(self, text="Messages: 0")
        self.msg_count_label.pack(fill="x", padx=12)
        self.char_count_label = ctk.CTkLabel(self, text="Chars: 0")
        self.char_count_label.pack(fill="x", padx=12)
        self.session_time_label = ctk.CTkLabel(self, text="Session: 0s")
        self.session_time_label.pack(fill="x", padx=12)
        self.avg_response_label = ctk.CTkLabel(self, text="Avg Resp: 0s")
        self.avg_response_label.pack(fill="x", padx=12)
        self.error_count_label = ctk.CTkLabel(self, text="Errors: 0")
        self.error_count_label.pack(fill="x", padx=12)
        self.reset_stats_btn = ctk.CTkButton(self, text="Reset Stats", command=self._reset_stats)
        self.reset_stats_btn.pack(fill="x", padx=12, pady=(4, 8))

        # Export conversation button
        self.export_btn = ctk.CTkButton(self, text="Export Conversation", command=self._export_conversation)
        self.export_btn.pack(fill="x", padx=12, pady=(8, 8))

        # Task export / import buttons
        self.export_tasks_btn = ctk.CTkButton(self, text="Export Tasks", command=self._export_tasks)
        self.export_tasks_btn.pack(fill="x", padx=12, pady=(4, 8))
        self.import_tasks_btn = ctk.CTkButton(self, text="Import Tasks", command=self._import_tasks)
        self.import_tasks_btn.pack(fill="x", padx=12, pady=(4, 8))
        # Analytics dashboard button
        self.analytics_btn = ctk.CTkButton(self, text="Analytics", command=self._open_analytics)
        self.analytics_btn.pack(fill="x", padx=12, pady=(4, 8))
        # Add tooltips
        self._add_tooltips()

    def register_chat_panel(self, chat_panel: object):
        """Store a reference to the ChatPanel so we can call its ``set_model``."""
        self._chat_panel = chat_panel

    def _send_to_chat(self, text: str, *, apply_template: bool = True):
        """Route a user message through the unified ChatPanel submission path."""
        if not self._chat_panel or not text.strip():
            return
        if hasattr(self._chat_panel, "submit_message"):
            self._chat_panel.submit_message(text, apply_template=apply_template)
        else:
            self._chat_panel._add_message("user", text)
            self._chat_panel.history.append({"role": "user", "content": text})
            self._chat_panel.send_btn.configure(state="disabled")
            if hasattr(self._chat_panel, "_fetch_reply"):
                import asyncio
                try:
                    asyncio.run(self._chat_panel._fetch_reply())
                except RuntimeError:
                    import threading
                    def _run():
                        asyncio.run(self._chat_panel._fetch_reply())
                    threading.Thread(target=_run, daemon=True).start()

    # ---------------------------------------------------------------------
    # Callbacks
    # ---------------------------------------------------------------------
    def _toggle_theme(self):
        new_mode = "dark" if self.theme_switch.get() else "light"
        # Apply the custom palette via theme manager.
        from ..theme_manager import apply_theme
        apply_theme(new_mode)
        try:
            db = Database()
            settings = SettingsService(db)
            settings.set("appearance_mode", new_mode)
        except Exception as e:
            print(f"Failed to persist appearance mode: {e}")

    def _model_changed(self, selection: str):
        model_id = MODEL_MAP.get(selection)
        if self._chat_panel and model_id:
            self._chat_panel.set_model(model_id)
        try:
            db = Database()
            settings = SettingsService(db)
            settings.set("selected_model", model_id)
        except Exception as e:
            print(f"Failed to persist selected model: {e}")

    def _clear_conversation(self):
        if self._chat_panel and hasattr(self._chat_panel, "history"):
            self._chat_panel.history.clear()
            for widget in self._chat_panel.message_frame.winfo_children():
                widget.destroy()
            if hasattr(self._chat_panel, "reset_telemetry"):
                self._chat_panel.reset_telemetry()

    def _toggle_tts(self):
        """Persist TTS playback toggle."""
        enabled = self.tts_checkbox.get()
        try:
            db = Database()
            settings = SettingsService(db)
            settings.set("tts_enabled", "1" if enabled else "0")
        except Exception as e:
            print(f"Failed to persist TTS setting: {e}")

    def _voice_pressed(self, event):
        self.voice_status_label.configure(text="Listening…")

    def _voice_released(self, event):
        self.voice_status_label.configure(text="")
        self._perform_voice_input()

    def _export_conversation(self):
        if self._chat_panel and hasattr(self._chat_panel, "export_conversation"):
            self._chat_panel.export_conversation()

    def _paste_clipboard(self):
        try:
            text = self.master.clipboard_get()
        except Exception as e:
            print(f"Clipboard read failed: {e}")
            return
        if not text:
            return
        self._send_to_chat(text)

    def _prompt_selected(self, selection: str):
        if not self._chat_panel:
            return
        sticky = bool(self.template_sticky_switch.get())
        if selection == "None":
            if hasattr(self._chat_panel, "set_template"):
                self._chat_panel.set_template(None, None, sticky=False)
            else:
                self._chat_panel.set_pending_template(None)
            return
        tmpl = get_template(selection)
        if tmpl and hasattr(self._chat_panel, "set_template"):
            self._chat_panel.set_template(tmpl.name, tmpl.prefix, tmpl.system, sticky=sticky)
        elif tmpl:
            self._chat_panel.set_pending_template(tmpl.prefix)

    def _toggle_template_sticky(self):
        sticky = bool(self.template_sticky_switch.get())
        if self._chat_panel and hasattr(self._chat_panel, "set_template_sticky"):
            self._chat_panel.set_template_sticky(sticky)
        # Re-apply current template selection with updated sticky flag.
        self._prompt_selected(self.prompt_var.get())

    def _web_search(self):
        query = self.web_search_entry.get().strip()
        if not query:
            return
        try:
            results = WebSearchFeature.search(query)
        except Exception as e:
            print(f"Web search failed: {e}")
            return
        self._send_to_chat(f"Here are web search results for my query:\n\n{results}\n\nPlease summarize the most relevant findings.")

    def _search_conversation(self):
        keyword = self.search_entry.get().strip()
        if self._chat_panel:
            self._chat_panel.filter_messages(keyword)

    def _attach_file(self):
        path = open_file(title="Select a file", filetypes=[("Text files", "*.txt"), ("PDF files", "*.pdf"), ("All files", "*.*")])
        if not path or not path.is_file():
            return
        if path.suffix.lower() == ".pdf":
            try:
                from ai_assistant.features.pdf_summarizer import PDFSummarizer
                summary = PDFSummarizer().summarize(str(path))
            except Exception as e:
                print(f"PDF summarization failed: {e}")
                summary = None
            content = summary if summary else f"[PDF attached: {path}]"
        else:
            try:
                with open(path, "r", encoding="utf-8") as f:
                    content = f.read()
            except Exception as e:
                print(f"File read failed: {e}")
                return
        if self._chat_panel:
            self._send_to_chat(content)

    def _custom_theme(self):
        try:
            colour = ctk.CTkColorPicker.get_color()
        except Exception:
            colour = "#FF5733"
        if not colour:
            return
        try:
            # Persist the chosen accent colour; the built‑in palettes will handle it.
            settings = SettingsService(Database())
            settings.set("accent_color", colour)
            theme = {"color": {"accent": colour}}
            try:
                ctk.set_default_color_theme(theme)
            except Exception:
                # CustomTkinter expects a theme file path; persist-only is still useful.
                pass
        except Exception as e:
            print(f"Failed to apply custom theme: {e}")

    def _manage_templates(self):
        """Open the template management dialog and refresh the dropdown afterwards."""
        if not hasattr(self, "_template_dialog") or not self._template_dialog.winfo_exists():
            self._template_dialog = TemplateManagerDialog(self)
            self._template_dialog.bind("<Destroy>", lambda _e: self._refresh_prompt_templates())
        else:
            self._template_dialog.focus()

    def _refresh_prompt_templates(self):
        options = ["None"] + template_names()
        current = self.prompt_var.get()
        self.prompt_dropdown.configure(values=options)
        if current not in options:
            self.prompt_var.set("None")
            self._prompt_selected("None")

    def _open_theme_editor(self):
        print("Theme editor is not available in this build.")

    def _open_analytics(self):
        AnalyticsPanel(self.master).grab_set()

    def _reset_stats(self):
        if self._chat_panel:
            try:
                if hasattr(self._chat_panel, "reset_telemetry"):
                    self._chat_panel.reset_telemetry()
                if hasattr(self._chat_panel, "reset_extended_metrics"):
                    self._chat_panel.reset_extended_metrics()
            except Exception as e:
                print(f"Failed to reset telemetry: {e}")
        self.msg_count_label.configure(text="Messages: 0")
        self.char_count_label.configure(text="Chars: 0")
        self.session_time_label.configure(text="Session: 0s")
        self.avg_response_label.configure(text="Avg Resp: 0s")
        self.error_count_label.configure(text="Errors: 0")

    def _add_tooltips(self):
        tooltips = {
            "theme_switch": "Toggle dark/light mode",
            "model_dropdown": "Select AI model",
            "clear_btn": "Clear the conversation history",
            "clipboard_btn": "Paste clipboard contents as a message",
            "prompt_dropdown": "Choose a prompt template",
            "template_sticky_switch": "Keep the selected template active for every message",
            "web_search_btn": "Search the web and send results to the AI",
            "note_btn": "Save a quick note",
            "reminder_btn": "Set a timed reminder",
            "search_btn": "Search messages for a keyword",
            "attach_btn": "Attach a file to the conversation",
            "voice_btn": "Activate voice input",
            "task_btn": "Create a task from the last assistant reply",
            "export_btn": "Export the conversation to a markdown file",
            "export_tasks_btn": "Export current tasks to a markdown file",
            "import_tasks_btn": "Import tasks from a markdown file",
            "reset_stats_btn": "Reset telemetry counters",
        }
        for attr, msg in tooltips.items():
            widget = getattr(self, attr, None)
            if widget:
                CTkTooltip(widget, message=msg)
        if hasattr(self, "search_entry"):
            CTkTooltip(self.search_entry, message="Enter a keyword to filter messages")
        if hasattr(self, "voice_lang_dropdown"):
            CTkTooltip(self.voice_lang_dropdown, message="Select voice input language")

    def _get_task_list_for_dropdown(self) -> str:
        """Get formatted list of tasks for the dropdown in reminder dialog."""
        try:
            tm = TaskManager()
            tasks = tm.list_tasks()
            if not tasks:
                return "No tasks available\nNone"

            lines = ["None"]  # Default option
            for task in tasks:
                task_id = task.get("id", "")
                title = task.get("title", "Untitled")
                if task_id and title:
                    lines.append(f"{task_id}: {title}")
            return "\n".join(lines)
        except Exception as e:
            print(f"Error getting task list: {e}")
            return "Error loading tasks\nNone"

    def _jump_to_task(self, task_id: str):
        """Jump to and highlight the specified task in the task list."""
        try:
            tm = TaskManager()
            tasks = tm.list_tasks()
            for idx, task in enumerate(tasks):
                if task.get("id") == task_id:
                    # Found the task, now we need to select/scroll to it
                    # Since we can't directly set focus to a specific widget in the scrollable frame,
                    # we'll refresh the task list and try to make it visible
                    self._refresh_task_list()

                    # Find the task frame and try to make it visible
                    # This is a simplified approach - in a real implementation we might
                    # want to scroll to the specific item
                    print(f"Jumped to task: {task.get('title', '')}")
                    break
        except Exception as e:
            print(f"Error jumping to task: {e}")

    def _toggle_task_completed(self, index: int, completed: bool):
        try:
            tm = TaskManager()
            if 0 <= index < len(tm.tasks):
                tm.toggle_completed(index)
                # Note: toggle_completed already saves, but we double-check the state to ensure consistency
                # If the completion state doesn't match what we wanted, we manually set it
                if tm.tasks[index].get("completed", False) != completed:
                    tm.tasks[index]["completed"] = completed
                    tm._save_tasks()
        except Exception as e:
            print(f"Failed to toggle task completed: {e}")
        self._refresh_task_list()

    def _export_tasks(self):
        try:
            tm = TaskManager()
            tasks = tm.list_tasks()
            if not tasks:
                print("No tasks to export.")
                return
            from datetime import datetime
            import pathlib
            folder = pathlib.Path(__file__).resolve().parents[2] / "data"
            folder.mkdir(parents=True, exist_ok=True)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            out_path = folder / f"tasks_{timestamp}.md"
            with out_path.open("w", encoding="utf-8") as f:
                for t in tasks:
                    title = t.get("title", "(no title)")
                    desc = t.get("description", "")
                    f.write(f"## {title}\n{desc}\n\n")
            print(f"Tasks exported to {out_path}")
        except Exception as e:
            print(f"Failed to export tasks: {e}")

    def _import_tasks(self):
        try:
            from tkinter import filedialog
            path = filedialog.askopenfilename(title="Select tasks markdown", filetypes=[("Markdown", "*.md"), ("All files", "*.*")])
            if not path:
                return
            with open(path, "r", encoding="utf-8") as f:
                content = f.read()
            tasks = []
            current = None
            for line in content.splitlines():
                if line.startswith("##"):
                    if current:
                        tasks.append(current)
                    current = {"title": line.lstrip("# ").strip(), "description": ""}
                else:
                    if current:
                        current["description"] += line + "\n"
            if current:
                tasks.append(current)
            tm = TaskManager()
            tm.clear_all()
            for t in tasks:
                tm.add_task(t["title"], t["description"].strip())
            self._refresh_task_list()
            print(f"Imported {len(tasks)} tasks from {path}")
        except Exception as e:
            print(f"Failed to import tasks: {e}")

    def _perform_voice_input(self):
        lang_code = self.voice_lang_var.get() if hasattr(self, "voice_lang_var") else "en-US"
        try:
            transcript = listen_and_transcribe(lang_code)
        except Exception as exc:
            print(f"Voice input error: {exc}")
            return
        if self._chat_panel:
            self._send_to_chat(transcript)

    def _add_note(self):
        dialog = ctk.CTkInputDialog(text="Note title:", title="Quick Note")
        title = dialog.get_input()
        if not title or not title.strip():
            return
        content_dialog = ctk.CTkInputDialog(text="Note content (optional):", title="Quick Note")
        content = content_dialog.get_input() or ""
        try:
            NotesManager().add_note(title.strip(), content.strip())
            print(f"Note saved: {title.strip()}")
        except Exception as e:
            print(f"Failed to save note: {e}")

    def _add_reminder(self):
        msg_dialog = ctk.CTkInputDialog(text="Reminder message:", title="Add Reminder")
        message = msg_dialog.get_input()
        if not message or not message.strip():
            return

        time_dialog = ctk.CTkInputDialog(
            text="When? (YYYY-MM-DD HH:MM, 24h):", title="Add Reminder"
        )
        time_str = time_dialog.get_input()
        if not time_str or not time_str.strip():
            return

        # Task selection dialog
        task_dialog = ctk.CTkInputDialog(
            text="Link to Task (optional):\n" + self._get_task_list_for_dropdown(),
            title="Add Reminder"
        )
        task_selection = task_dialog.get_input()

        try:
            from datetime import datetime
            remind_at = datetime.strptime(time_str.strip(), "%Y-%m-%d %H:%M")
            reminder_id = reminder_manager.add_reminder(message.strip(), remind_at)

            # Link to task if selected
            if task_selection and task_selection.strip() and task_selection.strip() != "None":
                # Extract task ID from selection (format: "ID: Title")
                try:
                    task_id = task_selection.split(":")[0].strip()
                    if task_id:
                        reminder_manager.link_reminder_to_task(reminder_id, task_id)
                except (IndexError, AttributeError):
                    pass  # Invalid selection format, ignore linking

            self.reminder_status.configure(text=f"Reminder set for {time_str.strip()}")
            print(f"Reminder set: {message.strip()} at {time_str.strip()}")
            self._refresh_reminder_list()  # Refresh to show the new reminder with link
        except ValueError:
            print("Invalid date format. Use YYYY-MM-DD HH:MM")
        except Exception as e:
            print(f"Failed to add reminder: {e}")

    def _poll_reminders(self):
        """Check for due reminders every 60 seconds."""
        try:
            due = reminder_manager.due_reminders()
            for r in due:
                msg = r.get("message", "Reminder")
                self.reminder_status.configure(text=f"Reminder: {msg}")
                print(f"REMINDER: {msg}")
                reminder_manager.remove_reminder(r["id"])
        except Exception as e:
            print(f"Reminder poll failed: {e}")
        self.after(60_000, self._poll_reminders)

    def _refresh_reminder_list(self):
        """Refresh the reminder list UI."""
        for widget in self.reminder_frame.winfo_children():
            try:
                widget.destroy()
            except Exception:
                pass

        try:
            reminders = reminder_manager.get_all()
        except Exception as e:
            print(f"Failed to load reminders: {e}")
            reminders = []

        # Task manager instance used to resolve reminders linked to tasks.
        try:
            task_manager = TaskManager()
        except Exception:
            task_manager = None

        for idx, reminder in enumerate(reminders):
            msg = reminder.get("message", "")
            remind_at = reminder.get("remind_at", "")
            linked_task_id = reminder.get("linked_task_id")

            # Format time
            time_str = ""
            if remind_at:
                try:
                    dt = datetime.fromisoformat(remind_at.replace("Z", "+00:00"))
                    time_str = dt.strftime("%Y-%m-%d %H:%M")
                except Exception:
                    time_str = remind_at

            # Main reminder text
            reminder_text = f"[{time_str}] {msg}" if time_str else msg

            row_frame = ctk.CTkFrame(self.reminder_frame)
            row_frame.pack(fill="x", padx=4, pady=2)

            # Reminder label
            lbl = ctk.CTkLabel(
                row_frame,
                text=reminder_text,
                wraplength=300,
                anchor="w",
            )
            lbl.pack(side="left", fill="x", expand=True, padx=2)

            # If linked to a task, show task title and snippet
            if linked_task_id:
                try:
                    task = task_manager.get_task_by_id(linked_task_id)
                    if task:
                        task_title = task.get("title", "")
                        task_snippet = task.get("description", "")[:100]  # First 100 chars
                        if len(task.get("description", "")) > 100:
                            task_snippet += "..."

                        task_text = f"🔗 {task_title}: {task_snippet}"
                        task_lbl = ctk.CTkLabel(
                            row_frame,
                            text=task_text,
                            wraplength=200,
                            anchor="w",
                            text_color=["#1F6AA5", "#DCE4EE"],  # Blueish
                            cursor="hand2",  # Hand cursor on hover
                        )
                        task_lbl.pack(side="left", padx=10)
                        # Bind click event to jump to task
                        task_lbl.bind("<Button-1>", lambda e, t_id=linked_task_id: self._jump_to_task(t_id))
                    else:
                        # Task not found
                        task_lbl = ctk.CTkLabel(
                            row_frame,
                            text="🔗 [Deleted Task]",
                            text_color=["#FF453A", "#FF453A"],  # Red
                        )
                        task_lbl.pack(side="left", padx=10)
                except Exception as e:
                    print(f"Error loading task for reminder {reminder.get('id')}: {e}")
                    task_lbl = ctk.CTkLabel(
                        row_frame,
                        text="🔗 [Error loading task]",
                        text_color=["#FF453A", "#FF453A"],
                    )
                    task_lbl.pack(side="left", padx=10)

            # Context menu for unlinking
            def show_context_menu(event, rem_id=reminder.get("id")):
                menu = tk.Menu(self, tearoff=0)
                menu.add_command(label="Unlink Task", command=lambda: self._unlink_reminder_from_task(rem_id))
                try:
                    menu.tk_popup(event.x_root, event.y_root)
                finally:
                    menu.grab_release()

            row_frame.bind("<Button-3>", show_context_menu)  # Right-click

        if reminders:
            # Add a button to clear all reminders? Not in the plan, but we can add for completeness.
            pass

    def _refresh_task_list(self):
        for widget in self.task_frame.winfo_children():
            try:
                widget.destroy()
            except Exception:
                pass
        try:
            # Get filtered tasks based on current UI selections
            tasks = self._get_filtered_tasks()
        except Exception as e:
            print(f"Failed to load tasks: {e}")
            tasks = []
        for idx, task in enumerate(tasks):
            title = task.get("title", "(no title)")
            desc = task.get("description", "")
            priority = task.get("priority")
            tags = task.get("tags", [])
            due_date = task.get("due_date")
            parts = [f"• {title}"]
            if desc:
                parts.append(f": {desc}")
            if priority:
                # Add priority with visual indicator
                priority_colors = {
                    "high": ("🔴", "#FF453A"),  # Red
                    "medium": ("🟡", "#FF9500"),  # Orange
                    "low": ("🟢", "#30D158")   # Green
                }
                priority_icon, priority_color = priority_colors.get(priority.lower(), ("⚪", "#8E8E93"))
                parts.append(f"{priority_icon} [{priority.title()}]")
            if tags:
                parts.append(f"[Tags: {', '.join(tags)}]")
            if task.get("recurrence"):
                recurrence = task["recurrence"]
                freq = recurrence.get("frequency", "").title()
                interval = recurrence.get("interval", 1)
                if interval > 1:
                    parts.append(f"[Repeat: Every {interval} {freq.lower()}]")
                else:
                    parts.append(f"[Repeat: {freq}]")
            # Check if task is overdue
            is_overdue = False
            if due_date and not task.get("completed", False):
                try:
                    due_date_obj = datetime.strptime(due_date, "%Y-%m-%d")
                    if due_date_obj.date() < datetime.now().date():
                        is_overdue = True
                except ValueError:
                    pass  # Invalid date format, ignore

            label_text = " ".join(parts)
            if is_overdue:
                label_text = f"⚠️ {label_text}"  # Add warning sign for overdue

            row_frame = ctk.CTkFrame(self.task_frame)
            row_frame.pack(fill="x", padx=4, pady=2)
            completed_var = ctk.BooleanVar(value=task.get("completed", False))
            chk = ctk.CTkCheckBox(row_frame, variable=completed_var, command=lambda i=idx, var=completed_var: self._toggle_task_completed(i, var.get()))
            chk.pack(side="left", padx=2)
            lbl = ctk.CTkLabel(
                row_frame,
                text=label_text,
                wraplength=400,
                anchor="w",
                text_color=["#FF453A", "#FF453A"] if is_overdue else None  # Red for overdue tasks
            )
            lbl.pack(side="left", fill="x", expand=True)
            sub_btn = ctk.CTkButton(
                row_frame, text="Add Sub‑task", width=80, command=lambda i=idx: self._add_subtask(i)
            )
            sub_btn.pack(side="right", padx=2)
            del_btn = ctk.CTkButton(row_frame, text="Delete", width=60, command=lambda i=idx: self._delete_task(i))
            del_btn.pack(side="right", padx=2)
        if tasks:
            clear_all_btn = ctk.CTkButton(self.task_frame, text="Clear All Tasks", command=self._clear_all_tasks)
            clear_all_btn.pack(fill="x", padx=4, pady=4)

    def _get_filtered_tasks(self) -> List[Dict[str, Any]]:
        """Get tasks filtered by current UI selections."""
        try:
            tm = TaskManager()
            # Get filter values from UI
            completed_filter = self.filter_completed_var.get()
            priority_filter = self.filter_priority_var.get()
            recurrence_filter = self.filter_recurrence_var.get() if hasattr(self, 'filter_recurrence_var') else "all"
            search_text = self.task_search_entry.get().strip() if hasattr(self, 'task_search_entry') else ""

            # Convert UI values to filter parameters
            completed = None if completed_filter == "all" else (completed_filter == "completed")
            priority = None if priority_filter == "all" else priority_filter
            tags = None  # Not implemented in UI yet
            due_before = None  # Not implemented in UI yet
            due_after = None   # Not implemented in UI yet
            search_text_filter = search_text if search_text else None
            recurrence = None if recurrence_filter == "all" else (recurrence_filter == "recurring")

            return tm.filter_tasks(
                completed=completed,
                priority=priority,
                tags=tags,
                due_before=due_before,
                due_after=due_after,
                search_text=search_text_filter,
                recurrence=recurrence
            )
        except Exception as e:
            print(f"Error filtering tasks: {e}")
            # Fallback to all tasks if filtering fails
            try:
                tm = TaskManager()
                return tm.list_tasks()
            except Exception:
                return []

    def _apply_task_filters(self, choice: str = None):
        """Apply task filters when UI controls change."""
        self._refresh_task_list()

    def _add_subtask(self, index: int):
        dialog = ctk.CTkInputDialog(text="Sub-task title:", title="Add Sub-task")
        title = dialog.get_input()
        if not title or not title.strip():
            return
        try:
            tm = TaskManager()
            tm.add_subtask(index, title.strip(), "")
            self._refresh_task_list()
        except Exception as e:
            print(f"Failed to add sub-task: {e}")

    def _delete_task(self, index: int):
        try:
            tm = TaskManager()
            tm.delete_task(index)
        except Exception as e:
            print(f"Failed to delete task: {e}")
        self._refresh_task_list()

    def _clear_all_tasks(self):
        try:
            tm = TaskManager()
            tm.clear_all()
        except Exception as e:
            print(f"Failed to clear tasks: {e}")
        self._refresh_task_list()

    

    def _create_task(self):
        if not self._chat_panel:
            return
        last_assistant = None
        for msg in reversed(self._chat_panel.history):
            if msg.get("role") == "assistant":
                last_assistant = msg.get("content")
                break
        if not last_assistant:
            print("No assistant message to create a task from.")
            return
        try:
            tm = TaskManager()
            tm.add_task_from_text(last_assistant)
            print("Task created from last assistant response.")
            self._refresh_task_list()
        except Exception as e:
            print(f"Task creation failed: {e}")

    def update_telemetry(self, msg_count: int, char_count: int, session_seconds: int, avg_response: float | None = None, error_count: int | None = None):
        self.msg_count_label.configure(text=f"Messages: {msg_count}")
        self.char_count_label.configure(text=f"Chars: {char_count}")
        self.session_time_label.configure(text=f"Session: {session_seconds}s")
        if avg_response is not None:
            self.avg_response_label.configure(text=f"Avg Resp: {avg_response:.1f}s")
        if error_count is not None:
            self.error_count_label.configure(text=f"Errors: {error_count}")
