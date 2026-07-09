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
from typing import Callable, Optional
from ai_assistant.features.task_manager import TaskManager
from ai_assistant.features.voice_assistant import listen_and_transcribe
from ai_assistant.config import ANTHROPIC_MODEL
from ai_assistant.services.file_dialog import open_file

from ai_assistant.services.settings_service import SettingsService
from ai_assistant.database.database import Database
# removed ThemeEditorDialog import
from ai_assistant.gui.view.analytics_panel import AnalyticsPanel
from ..themes import CORNER_RADIUS

# A small helper to map display names to model identifiers.
import os
MODEL_MAP = {
    "Gemini": os.getenv("GEMINI_MODEL", "gemini-1.5-flash"),
}


class SideBar(ctk.CTkFrame):
    """Compact sidebar with theme and model controls.

    The sidebar registers a callback with the ``ChatPanel`` so that model changes
    propagate to the active ``AIClient`` instance.
    """

    def __init__(self, master: ctk.CTk, width: int = 200, **kwargs):
        super().__init__(master, width=width, corner_radius=CORNER_RADIUS, **kwargs)
        self._chat_panel: Optional[object] = None
        self._build_ui()
        # Load persisted UI preferences.
        self._load_persisted_settings()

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
        ctk.CTkLabel(self, text="Settings", font=ctk.CTkFont(size=15, weight="bold")).pack(pady=(14, 8))

        # Theme toggle.
        self.theme_switch = ctk.CTkSwitch(self, text="Dark Mode", command=self._toggle_theme)
        self.theme_switch.select() if ctk.get_appearance_mode() == "dark" else self.theme_switch.deselect()
        self.theme_switch.pack(pady=8)

        # Model selector dropdown.
        ctk.CTkLabel(self, text="Model:", anchor="w").pack(fill="x", padx=12, pady=(12, 4))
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
        ctk.CTkLabel(self, text="Prompt Template:", anchor="w").pack(fill="x", padx=12)
        self.prompt_var = ctk.StringVar(value="None")
        self.prompt_dropdown = ctk.CTkOptionMenu(self, values=["None", "Summarize", "Explain", "Generate Code"], variable=self.prompt_var, command=self._prompt_selected)
        self.prompt_dropdown.pack(fill="x", padx=12, pady=(4, 8))

        # Search Conversation
        ctk.CTkLabel(self, text="Search Messages:", anchor="w").pack(fill="x", padx=12)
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
        ctk.CTkLabel(self, text="Voice Language", anchor="w").pack(fill="x", padx=12)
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
        if self._chat_panel:
            self._chat_panel._add_message("user", text)
            self._chat_panel.history.append({"role": "user", "content": text})
            self._chat_panel.send_btn.configure(state="disabled")
            if hasattr(self._chat_panel, "_fetch_reply"):
                self._chat_panel._fetch_reply()

    def _prompt_selected(self, selection: str):
        templates = {"Summarize": "Summarize the following text:\n", "Explain": "Explain the concept described below:\n", "Generate Code": "Generate Python code for the following description:\n"}
        tmpl = templates.get(selection)
        if tmpl and self._chat_panel:
            self._chat_panel.set_pending_template(tmpl)
        elif self._chat_panel:
            self._chat_panel.set_pending_template(None)

    def _search_conversation(self):
        keyword = self.search_entry.get().strip()
        if self._chat_panel:
            self._chat_panel.filter_messages(keyword)

    def _attach_file(self):
        path = open_file(title="Select a file", filetypes=[("Text files", "*.txt"), ("PDF files", "*.pdf"), ("All files", "*.*")])
        if not path or not path.exists():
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
            self._chat_panel._add_message("user", content)
            self._chat_panel.history.append({"role": "user", "content": content})
            self._chat_panel.send_btn.configure(state="disabled")
            if hasattr(self._chat_panel, "_fetch_reply"):
                self._chat_panel._fetch_reply()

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
            # No custom theme file is applied to avoid breaking CustomTkinter's theme structure.
        except Exception as e:
            print(f"Failed to apply custom theme: {e}")

    def _open_theme_editor(self):
        ThemeEditorDialog(self.master).grab_set()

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
        tooltips = {"theme_switch": "Toggle dark/light mode", "model_dropdown": "Select AI model", "clear_btn": "Clear the conversation history", "clipboard_btn": "Paste clipboard contents as a message", "prompt_dropdown": "Choose a prompt template", "search_btn": "Search messages for a keyword", "attach_btn": "Attach a file to the conversation", "theme_color_btn": "Pick a custom accent colour", "voice_btn": "Activate voice input", "task_btn": "Create a task from the last assistant reply", "export_btn": "Export the conversation to a markdown file", "export_tasks_btn": "Export current tasks to a markdown file", "import_tasks_btn": "Import tasks from a markdown file", "reset_stats_btn": "Reset telemetry counters"}
        for attr, msg in tooltips.items():
            widget = getattr(self, attr, None)
            if widget:
                CTkTooltip(widget, message=msg)
        if hasattr(self, "search_entry"):
            CTkTooltip(self.search_entry, message="Enter a keyword to filter messages")
        if hasattr(self, "voice_lang_dropdown"):
            CTkTooltip(self.voice_lang_dropdown, message="Select voice input language")

    def _toggle_task_completed(self, index: int, completed: bool):
        try:
            tm = TaskManager()
            if 0 <= index < len(tm.tasks):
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
            self._chat_panel._add_message("user", transcript)
            self._chat_panel.history.append({"role": "user", "content": transcript})
            self._chat_panel.send_btn.configure(state="disabled")
            if hasattr(self._chat_panel, "_fetch_reply"):
                self._chat_panel._fetch_reply()

    def _refresh_task_list(self):
        for widget in self.task_frame.winfo_children():
            try:
                widget.destroy()
            except Exception:
                pass
        try:
            tm = TaskManager()
            tasks = tm.list_tasks()
        except Exception as e:
            print(f"Failed to load tasks: {e}")
            tasks = []
        for idx, task in enumerate(tasks):
            title = task.get("title", "(no title)")
            desc = task.get("description", "")
            priority = task.get("priority")
            tags = task.get("tags", [])
            parts = [f"• {title}"]
            if desc:
                parts.append(f": {desc}")
            if priority:
                parts.append(f"[Priority: {priority.title()}]")
            if tags:
                parts.append(f"[Tags: {', '.join(tags)}]")
            label_text = " ".join(parts)
            row_frame = ctk.CTkFrame(self.task_frame)
            row_frame.pack(fill="x", padx=4, pady=2)
            completed_var = ctk.BooleanVar(value=task.get("completed", False))
            chk = ctk.CTkCheckBox(row_frame, variable=completed_var, command=lambda i=idx, var=completed_var: self._toggle_task_completed(i, var.get()))
            chk.pack(side="left", padx=2)
            lbl = ctk.CTkLabel(row_frame, text=label_text, wraplength=400, anchor="w")
            lbl.pack(side="left", fill="x", expand=True)
            sub_btn = ctk.CTkButton(row_frame, text="Add Sub‑task", width=80, command=lambda i=idx: print(f"Add sub‑task to {i} (TODO UI)"))
            sub_btn.pack(side="right", padx=2)
            del_btn = ctk.CTkButton(row_frame, text="Delete", width=60, command=lambda i=idx: self._delete_task(i))
            del_btn.pack(side="right", padx=2)
        if tasks:
            clear_all_btn = ctk.CTkButton(self.task_frame, text="Clear All Tasks", command=self._clear_all_tasks)
            clear_all_btn.pack(fill="x", padx=4, pady=4)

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
