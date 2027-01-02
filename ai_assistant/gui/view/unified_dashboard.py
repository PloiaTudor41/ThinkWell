"""UnifiedDashboard – a single tabbed interface for ThinkWell.

This module replaces the old card layout (``DashboardView``) with one cohesive
workspace. A slim navigation rail on the left switches between focused pages:

* **Chat** – the shared :class:`~ai_assistant.gui.view.chat_panel.ChatPanel`
  plus a compact toolbar (templates, web search, attach, paste, voice, search,
  clear, export).
* **Tasks** – create / filter / complete / sub-task / delete / import / export.
* **Reminders** – timed reminders, optional task linking, 60‑second polling.
* **Notes** – quick notes with delete.
* **Pomodoro** – the reusable :class:`~ai_assistant.pomodoro.timer_panel.PomodoroPanel`.
* **Analytics** – daily usage stats and the live session telemetry receiver.
* **Settings** – theme, model, voice language, TTS, template management.

The dashboard is a drop‑in replacement for ``DashboardView``: it accepts the
same ``parent`` argument and exposes a ``.chat`` attribute (the ``ChatPanel``),
which ``gui/app.py`` relies on via ``main_win.dashboard.chat``.

The legacy :class:`~ai_assistant.gui.view.sidebar.SideBar` is intentionally left
untouched (tests depend on it); the logic it contained is mirrored here in a
cleaner, tab‑scoped form.
"""

from __future__ import annotations

import os
import tkinter as tk
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

import customtkinter as ctk

# Optional tooltip helper – no‑op if the installed CustomTkinter lacks it.
try:  # pragma: no cover - depends on runtime library
    from customtkinter import CTkTooltip  # type: ignore
except Exception:  # pragma: no cover
    class CTkTooltip:  # noqa: D401
        """Fallback dummy tooltip – does nothing on unsupported versions."""

        def __init__(self, *args, **kwargs):
            pass

from ai_assistant.config import ANTHROPIC_MODEL
from ai_assistant.database.database import Database
from ai_assistant.features.notes_manager import NotesManager
from ai_assistant.features.prompt_templates import get_template, template_names
from ai_assistant.features.reminder_system import reminder_manager
from ai_assistant.features.task_manager import TaskManager
from ai_assistant.features.voice_assistant import listen_and_transcribe
from ai_assistant.features.web_search import WebSearchFeature
from ai_assistant.services.file_dialog import open_file
from ai_assistant.services.settings_service import SettingsService
from ai_assistant.services.telemetry_service import get_daily_stats

from .chat_panel import ChatPanel
from .template_manager_dialog import TemplateManagerDialog
from ..color_utils import mix_hex
from ..theme_schemes import SCHEMES, SCHEME_DEFAULT, theme_store
from ...pomodoro.timer_panel import PomodoroPanel

# Display name -> model identifier (mirrors the legacy sidebar mapping).
MODEL_MAP = {
    "Gemini": os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
}

# Visual priority indicators: name -> (emoji, colour).
PRIORITY_ICONS = {
    "high": ("🔴", "#FF453A"),
    "medium": ("🟡", "#FF9500"),
    "low": ("🟢", "#30D158"),
}

VOICE_LANGUAGES = ["en-US", "es-ES", "de-DE", "fr-FR", "zh-CN"]

# ---------------------------------------------------------------------------
# Soft, friendly palette (card‑based reference design)
# Colours that differ between modes are given as ``[light, dark]`` so
# CustomTkinter switches them automatically.
# ---------------------------------------------------------------------------
CARD = "#FFFFFF"
CARD_BORDER = "#E4E9F5"
CARD_DARK = "#20263A"
CARD_BORDER_DARK = "#333B55"

ROW = "#F6F8FC"
ROW_DARK = "#272E44"

TEXT = "#232B36"
TEXT_MUTED = "#7A8299"
TEXT_DARK = "#F2F4F9"
TEXT_MUTED_DARK = "#98A0B5"

ACCENT = "#4F6EF7"
ACCENT_HOVER = "#3D5BE0"
ACCENT_SOFT = "#E7EDFE"
ACCENT_SOFT_DARK = "#2C3757"
ACCENT_TEXT_DARK = "#93A9FF"

RADIUS = 16
BUTTON_RADIUS = 10

_DANGER = "#E5484D"
_DANGER_HOVER = "#C93A3E"
_SOFT_DANGER = "#FCE9EA"
_SOFT_DANGER_HOVER = "#F6D2D4"
_SOFT_DANGER_TEXT = "#C93A3E"
_SOFT_DANGER_TEXT_DARK = "#FF8F98"


def _refresh_palette() -> None:
    """Sync the module‑level accent constants with the active color scheme.

    Called at import time and again whenever the user picks a new scheme;
    every styling helper below reads the globals at call time, so a rebuild
    of the pages automatically paints the new combination.
    """
    global ACCENT, ACCENT_HOVER, ACCENT_SOFT, ACCENT_SOFT_DARK, ACCENT_TEXT_DARK
    scheme = theme_store.current()
    ACCENT = scheme.accent
    ACCENT_HOVER = scheme.accent_hover
    ACCENT_SOFT = scheme.accent_soft
    ACCENT_SOFT_DARK = scheme.accent_soft_dark
    ACCENT_TEXT_DARK = scheme.accent_text_dark


_refresh_palette()


def _soft_hover() -> List[str]:
    """Tinted hover colours derived from the active scheme's soft surfaces."""
    return [
        mix_hex(ACCENT, "#FFFFFF", 0.70),
        mix_hex(ACCENT_SOFT_DARK, "#FFFFFF", 0.14),
    ]


def _primary_button_kwargs() -> Dict[str, Any]:
    """Styling kwargs for primary (accent blue) action buttons."""
    return {
        "fg_color": ACCENT,
        "hover_color": ACCENT_HOVER,
        "text_color": "#FFFFFF",
        "corner_radius": BUTTON_RADIUS,
    }


def _soft_button_kwargs() -> Dict[str, Any]:
    """Styling kwargs for secondary buttons (soft blue tint)."""
    return {
        "fg_color": [ACCENT_SOFT, ACCENT_SOFT_DARK],
        "hover_color": _soft_hover(),
        "text_color": [ACCENT, ACCENT_TEXT_DARK],
        "corner_radius": BUTTON_RADIUS,
    }


def _danger_button_kwargs() -> Dict[str, Any]:
    """Styling kwargs for destructive bulk actions (solid red)."""
    return {
        "fg_color": _DANGER,
        "hover_color": _DANGER_HOVER,
        "text_color": "#FFFFFF",
        "corner_radius": BUTTON_RADIUS,
    }


def _soft_danger_button_kwargs() -> Dict[str, Any]:
    """Styling kwargs for row‑level destructive actions (soft red tint)."""
    return {
        "fg_color": [_SOFT_DANGER, "#3A2430"],
        "hover_color": [_SOFT_DANGER_HOVER, "#4A2E3A"],
        "text_color": [_SOFT_DANGER_TEXT, _SOFT_DANGER_TEXT_DARK],
        "corner_radius": BUTTON_RADIUS,
    }


def _entry_kwargs() -> Dict[str, Any]:
    """Styling kwargs for text inputs."""
    return {
        "fg_color": [CARD, "#2A3147"],
        "border_color": [CARD_BORDER, CARD_BORDER_DARK],
        "text_color": [TEXT, TEXT_DARK],
        "corner_radius": BUTTON_RADIUS,
    }


def _option_menu_kwargs() -> Dict[str, Any]:
    """Styling kwargs for dropdown menus."""
    return {
        "fg_color": [CARD, "#2A3147"],
        "button_color": [ACCENT_SOFT, ACCENT_SOFT_DARK],
        "button_hover_color": _soft_hover(),
        "text_color": [TEXT, TEXT_DARK],
        "dropdown_fg_color": [CARD, "#2A3147"],
        "dropdown_hover_color": [ACCENT_SOFT, ACCENT_SOFT_DARK],
        "dropdown_text_color": [TEXT, TEXT_DARK],
        "corner_radius": BUTTON_RADIUS,
    }


def _row_kwargs() -> Dict[str, Any]:
    """Styling kwargs for list rows inside cards."""
    return {
        "fg_color": [ROW, ROW_DARK],
        "corner_radius": BUTTON_RADIUS,
    }


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------
def _find_task_index(tm: TaskManager, task_id: Optional[str]) -> int:
    """Return the index of the top‑level task with *task_id*, or ``-1``."""
    if not task_id:
        return -1
    for i, task in enumerate(tm.tasks):
        if task.get("id") == task_id:
            return i
    return -1


def _find_parent_index(tm: TaskManager, task_id: Optional[str]) -> int:
    """If *task_id* is a sub‑task, return its top‑level parent's index, else ``-1``."""
    if not task_id:
        return -1
    for i, task in enumerate(tm.tasks):
        for sub in task.get("subtasks") or []:
            if sub.get("id") == task_id:
                return i
    return -1


def _mutate_task_by_id(tm: TaskManager, task_id: Optional[str], fn: Callable[[Dict[str, Any]], None]) -> bool:
    """Apply *fn(task_dict)* to the task (or sub‑task) with *task_id* and save.

    Returns ``True`` if a matching task was found and mutated.
    """
    if not task_id:
        return False

    def walk(tasks: List[Dict[str, Any]]) -> bool:
        for task in tasks:
            if task.get("id") == task_id:
                fn(task)
                tm._save_tasks()
                return True
            if walk(task.get("subtasks") or []):
                return True
        return False

    return walk(tm.tasks)


def _delete_task_by_id(tm: TaskManager, task_id: Optional[str]) -> bool:
    """Delete the task (or sub‑task) with *task_id*. Returns ``True`` on success."""
    if not task_id:
        return False
    idx = _find_task_index(tm, task_id)
    if idx >= 0:
        tm.delete_task(idx)
        return True

    def walk(tasks: List[Dict[str, Any]]) -> bool:
        for task in tasks:
            subs = task.get("subtasks") or []
            for j, sub in enumerate(subs):
                if sub.get("id") == task_id:
                    del subs[j]
                    tm._save_tasks()
                    return True
            if walk(subs):
                return True
        return False

    return walk(tm.tasks)


# ---------------------------------------------------------------------------
# Dialogs
# ---------------------------------------------------------------------------
class _BaseDialog(ctk.CTkToplevel):
    """Minimal modal dialog with a title and body area.

    Subclasses add their fields to ``self.body`` during ``__init__`` and then
    call :meth:`_add_action_buttons` so the Cancel/OK row lands *below* them.
    """

    def __init__(self, master, title: str, on_ok: Callable[[bool], bool], **kwargs):
        super().__init__(master, **kwargs)
        self.title(title)
        self.resizable(False, False)
        self._on_ok = on_ok
        ctk.CTkLabel(
            self,
            text=title,
            font=ctk.CTkFont(size=14, weight="bold"),
        ).pack(padx=18, pady=(14, 6))
        self.body = ctk.CTkFrame(self, fg_color="transparent")
        self.body.pack(padx=18, pady=4, fill="both", expand=True)
        try:
            self.transient(master)
            self.grab_set()
            self.focus_set()
        except Exception:
            pass

    def _add_action_buttons(self):
        buttons = ctk.CTkFrame(self.body, fg_color="transparent")
        buttons.pack(fill="x", pady=(14, 14))
        ctk.CTkButton(
            buttons, text="Cancel", width=84, command=self.destroy,
            fg_color=["#EEF1F6", "#2A3147"], hover_color=["#DDE3EC", "#343C57"],
            text_color=[TEXT, TEXT_DARK], corner_radius=BUTTON_RADIUS,
        ).pack(side="right", padx=(8, 0))
        ctk.CTkButton(buttons, text="OK", width=84, command=self._handle_ok, **_primary_button_kwargs()).pack(side="right")

    def _handle_ok(self):
        try:
            ok = self._on_ok(True)
        except Exception as exc:  # pragma: no cover - defensive
            print(f"Dialog action failed: {exc}")
            ok = False
        if ok:
            self.destroy()


class TaskDialog(_BaseDialog):
    """Create a new task with title, description, priority, due date and tags."""

    def __init__(self, master, on_save: Callable[[Dict[str, Any]], None]):
        self._on_save = on_save
        super().__init__(master, "New Task", lambda _=True: self._submit())
        self.title_var = ctk.StringVar()
        self._labelled_entry("Title", self.title_var, width=320)
        ctk.CTkLabel(self.body, text="Description:", anchor="w").pack(fill="x", pady=(6, 0))
        self.desc_box = ctk.CTkTextbox(self.body, height=76, width=320)
        self.desc_box.pack(fill="x", pady=(2, 6))
        row = ctk.CTkFrame(self.body, fg_color="transparent")
        row.pack(fill="x", pady=2)
        ctk.CTkLabel(row, text="Priority:").pack(side="left")
        self.priority_var = ctk.StringVar(value="None")
        ctk.CTkOptionMenu(row, values=["None", "low", "medium", "high"], variable=self.priority_var, width=100).pack(side="left", padx=6)
        ctk.CTkLabel(row, text="Due (YYYY-MM-DD):").pack(side="left", padx=(12, 0))
        self.due_var = ctk.StringVar()
        ctk.CTkEntry(row, textvariable=self.due_var, width=110).pack(side="left", padx=6)
        row2 = ctk.CTkFrame(self.body, fg_color="transparent")
        row2.pack(fill="x", pady=2)
        ctk.CTkLabel(row2, text="Tags (comma separated):").pack(side="left")
        self.tags_var = ctk.StringVar()
        ctk.CTkEntry(row2, textvariable=self.tags_var, width=200).pack(side="left", padx=6)
        self._add_action_buttons()

    def _labelled_entry(self, label: str, var, width: int = 300):
        ctk.CTkLabel(self.body, text=f"{label}:", anchor="w").pack(fill="x")
        ctk.CTkEntry(self.body, textvariable=var, width=width).pack(fill="x", pady=(2, 6))

    def _submit(self) -> bool:
        title = self.title_var.get().strip()
        if not title:
            return False
        description = self.desc_box.get("1.0", "end").strip()
        priority = self.priority_var.get()
        priority = None if priority == "None" else priority
        due = self.due_var.get().strip() or None
        if due:
            try:
                datetime.strptime(due, "%Y-%m-%d")
            except ValueError:
                return False
        tags = [t.strip() for t in self.tags_var.get().split(",") if t.strip()]
        self._on_save(
            {
                "title": title,
                "description": description,
                "priority": priority,
                "due_date": due,
                "tags": tags or None,
            }
        )
        return True


class ReminderDialog(_BaseDialog):
    """Create a reminder with an optional task link."""

    def __init__(self, master, on_save: Callable[[Dict[str, Any]], None]):
        self._on_save = on_save
        super().__init__(master, "Add Reminder", lambda _=True: self._submit())
        self.message_var = ctk.StringVar()
        ctk.CTkLabel(self.body, text="Message:", anchor="w").pack(fill="x")
        ctk.CTkEntry(self.body, textvariable=self.message_var, width=320, **_entry_kwargs()).pack(fill="x", pady=(2, 6))
        ctk.CTkLabel(self.body, text="When? (YYYY-MM-DD HH:MM, 24h):", anchor="w").pack(fill="x")
        self.time_var = ctk.StringVar()
        ctk.CTkEntry(self.body, textvariable=self.time_var, width=170, **_entry_kwargs()).pack(fill="x", pady=(2, 6))
        ctk.CTkLabel(self.body, text="Link to task (optional):", anchor="w").pack(fill="x")
        self.task_options, self.task_labels = _task_options()
        self.task_var = ctk.StringVar(value="None")
        self.task_menu = ctk.CTkOptionMenu(self.body, values=self.task_labels, variable=self.task_var, width=320, **_option_menu_kwargs())
        self.task_menu.pack(fill="x", pady=(2, 4))
        self._add_action_buttons()

    def _submit(self) -> bool:
        message = self.message_var.get().strip()
        time_str = self.time_var.get().strip()
        if not message or not time_str:
            return False
        try:
            remind_at = datetime.strptime(time_str, "%Y-%m-%d %H:%M")
        except ValueError:
            return False
        task_id = None
        selection = self.task_var.get()
        if selection and selection != "None":
            # The option menu shows "id: title"; the value maps back via task_options.
            task_id = self.task_options.get(selection)
        self._on_save({"message": message, "remind_at": remind_at, "task_id": task_id})
        return True


class NoteDialog(_BaseDialog):
    """Create a quick note with a title and free‑form content."""

    def __init__(self, master, on_save: Callable[[Dict[str, Any]], None]):
        self._on_save = on_save
        super().__init__(master, "Quick Note", lambda _=True: self._submit())
        self.title_var = ctk.StringVar()
        ctk.CTkLabel(self.body, text="Title:", anchor="w").pack(fill="x")
        ctk.CTkEntry(self.body, textvariable=self.title_var, width=320, **_entry_kwargs()).pack(fill="x", pady=(2, 6))
        ctk.CTkLabel(self.body, text="Content:", anchor="w").pack(fill="x")
        self.content_box = ctk.CTkTextbox(self.body, height=100, width=320, border_color=[CARD_BORDER, CARD_BORDER_DARK])
        self.content_box.pack(fill="x", pady=(2, 4))
        self._add_action_buttons()

    def _submit(self) -> bool:
        title = self.title_var.get().strip()
        if not title:
            return False
        content = self.content_box.get("1.0", "end").strip()
        self._on_save({"title": title, "content": content})
        return True


def _task_options():
    """Return ``(id->label, [labels])`` for the reminder task dropdown."""
    labels: List[str] = ["None"]
    id_to_label: Dict[str, str] = {}
    try:
        tasks = TaskManager().list_tasks()
    except Exception as exc:  # pragma: no cover - defensive
        print(f"Could not load tasks for reminder dialog: {exc}")
        tasks = []
    for task in tasks:
        task_id = task.get("id", "")
        title = task.get("title", "Untitled")
        if task_id and title:
            label = f"{task_id[:8]}: {title}"
            labels.append(label)
            id_to_label[label] = task_id
    return id_to_label, labels


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------
class ChatPage(ctk.CTkFrame):
    """Chat tab: a compact tool row above the shared :class:`ChatPanel`."""

    def __init__(self, master, voice_lang_var: Optional[ctk.StringVar], status_callback=None, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self._voice_lang_var = voice_lang_var
        self._status = status_callback or (lambda text: None)
        self._build_toolbar()
        self.toolbar.pack(fill="x", padx=2, pady=(0, 6))
        self.chat_panel = ChatPanel(self, fg_color="transparent", border_width=0)
        self.chat_panel.pack(fill="both", expand=True, padx=2, pady=(2, 6))

    def rebuild_toolbar(self, before=None):
        """Destroy and rebuild the toolbar with the active color scheme.

        Used by the dashboard when the scheme changes – the chat panel itself
        keeps its history, only the surrounding chrome is repainted.
        """
        try:
            self.toolbar.destroy()
        except Exception:
            pass
        self._build_toolbar()
        if before is not None:
            self.toolbar.pack(fill="x", padx=2, pady=(0, 6), before=before)
        else:
            self.toolbar.pack(fill="x", padx=2, pady=(0, 6))

    # -- toolbar ------------------------------------------------------------
    def _build_toolbar(self):
        self.toolbar = ctk.CTkFrame(
            self,
            corner_radius=RADIUS,
            fg_color=[CARD, CARD_DARK],
            border_width=1,
            border_color=[CARD_BORDER, CARD_BORDER_DARK],
        )

        # Row 1 – templates, web search, attachments, voice.
        row1 = ctk.CTkFrame(self.toolbar, fg_color="transparent")
        row1.pack(fill="x", padx=8, pady=(6, 2))
        self.prompt_var = ctk.StringVar(value="None")
        self.template_sticky_switch = ctk.CTkSwitch(row1, text="Sticky", width=84, command=self._toggle_template_sticky, progress_color=[ACCENT, ACCENT])
        self.template_sticky_switch.pack(side="left", padx=(0, 6))
        self.prompt_dropdown = ctk.CTkOptionMenu(row1, values=["None"], variable=self.prompt_var, command=self._prompt_selected, width=130, **_option_menu_kwargs())
        self.prompt_dropdown.pack(side="left", padx=(0, 8))
        self._refresh_prompt_templates()

        self.web_search_entry = ctk.CTkEntry(row1, placeholder_text="Search web…", width=140, **_entry_kwargs())
        self.web_search_entry.pack(side="left", padx=(0, 4))
        self.web_search_entry.bind("<Return>", lambda _e: self._web_search())
        ctk.CTkButton(row1, text="🔎", width=36, command=self._web_search, **_soft_button_kwargs()).pack(side="left", padx=(0, 10))

        ctk.CTkButton(row1, text="📎", width=36, command=self._attach_file, **_soft_button_kwargs()).pack(side="left", padx=(0, 4))
        ctk.CTkButton(row1, text="📋", width=36, command=self._paste_clipboard, **_soft_button_kwargs()).pack(side="left", padx=(0, 10))

        self.voice_btn = ctk.CTkButton(row1, text="🎤", width=36, **_soft_button_kwargs())
        self.voice_btn.pack(side="left", padx=(0, 4))
        self.voice_btn.bind("<ButtonPress-1>", self._voice_pressed)
        self.voice_btn.bind("<ButtonRelease-1>", self._voice_released)
        self.voice_status_label = ctk.CTkLabel(row1, text="", width=70, text_color=[TEXT_MUTED, TEXT_MUTED_DARK])
        self.voice_status_label.pack(side="left")

        # Row 2 – conversation search, clear, export.
        row2 = ctk.CTkFrame(self.toolbar, fg_color="transparent")
        row2.pack(fill="x", padx=8, pady=(2, 6))
        self.search_entry = ctk.CTkEntry(row2, placeholder_text="Search messages", width=150, **_entry_kwargs())
        self.search_entry.pack(side="left", padx=(0, 4))
        self.search_entry.bind("<Return>", lambda _e: self._search_conversation())
        ctk.CTkButton(row2, text="🔍", width=36, command=self._search_conversation, **_soft_button_kwargs()).pack(side="left", padx=(0, 10))
        ctk.CTkButton(row2, text="🧹 Clear", width=80, command=self._clear_conversation, **_soft_button_kwargs()).pack(side="left", padx=(0, 4))
        ctk.CTkButton(row2, text="💾 Export", width=84, command=self._export_conversation, **_soft_button_kwargs()).pack(side="left")

    # -- template handling --------------------------------------------------
    def _prompt_selected(self, selection: str):
        sticky = bool(self.template_sticky_switch.get()) if hasattr(self, "template_sticky_switch") else False
        if selection == "None":
            if hasattr(self.chat_panel, "set_template"):
                self.chat_panel.set_template(None, None, sticky=False)
            else:  # pragma: no cover - older ChatPanel fallback
                self.chat_panel.set_pending_template(None)
            return
        tmpl = get_template(selection)
        if tmpl and hasattr(self.chat_panel, "set_template"):
            self.chat_panel.set_template(tmpl.name, tmpl.prefix, tmpl.system, sticky=sticky)
        elif tmpl:  # pragma: no cover - older ChatPanel fallback
            self.chat_panel.set_pending_template(tmpl.prefix)

    def _toggle_template_sticky(self):
        sticky = bool(self.template_sticky_switch.get())
        if hasattr(self.chat_panel, "set_template_sticky"):
            self.chat_panel.set_template_sticky(sticky)
        self._prompt_selected(self.prompt_var.get())

    def _refresh_prompt_templates(self):
        options = ["None"] + template_names()
        current = self.prompt_var.get()
        self.prompt_dropdown.configure(values=options)
        if current not in options:
            self.prompt_var.set("None")
            self._prompt_selected("None")

    # -- chat actions -------------------------------------------------------
    def _send_to_chat(self, text: str, *, apply_template: bool = True):
        if not text or not text.strip():
            return
        if hasattr(self.chat_panel, "submit_message"):
            self.chat_panel.submit_message(text, apply_template=apply_template)

    def _web_search(self):
        query = self.web_search_entry.get().strip()
        if not query:
            return
        try:
            results = WebSearchFeature.search(query)
        except Exception as exc:
            print(f"Web search failed: {exc}")
            return
        self._send_to_chat(
            f"Here are web search results for my query:\n\n{results}\n\nPlease summarize the most relevant findings."
        )

    def _search_conversation(self):
        keyword = self.search_entry.get().strip()
        self.chat_panel.filter_messages(keyword)

    def _clear_conversation(self):
        if hasattr(self.chat_panel, "history"):
            self.chat_panel.history.clear()
        for widget in self.chat_panel.message_frame.winfo_children():
            try:
                widget.destroy()
            except Exception:
                pass
        if hasattr(self.chat_panel, "reset_telemetry"):
            self.chat_panel.reset_telemetry()

    def _export_conversation(self):
        self.chat_panel.export_conversation()

    def _paste_clipboard(self):
        try:
            text = self.winfo_toplevel().clipboard_get()
        except Exception as exc:
            print(f"Clipboard read failed: {exc}")
            return
        if text:
            self._send_to_chat(text)

    def _attach_file(self):
        path = open_file(
            title="Select a file",
            filetypes=[("Text files", "*.txt"), ("PDF files", "*.pdf"), ("All files", "*.*")],
        )
        if not path or not path.is_file():
            return
        if path.suffix.lower() == ".pdf":
            try:
                from ai_assistant.features.pdf_summarizer import PDFSummarizer

                summary = PDFSummarizer().summarize(str(path))
            except Exception as exc:
                print(f"PDF summarization failed: {exc}")
                summary = None
            content = summary if summary else f"[PDF attached: {path}]"
        else:
            try:
                with open(path, "r", encoding="utf-8") as fh:
                    content = fh.read()
            except Exception as exc:
                print(f"File read failed: {exc}")
                return
        self._send_to_chat(content)

    def _voice_pressed(self, _event):
        self.voice_status_label.configure(text="Listening…")

    def _voice_released(self, _event):
        self.voice_status_label.configure(text="")
        self._perform_voice_input()

    def _perform_voice_input(self):
        lang_code = self._voice_lang_var.get() if self._voice_lang_var else "en-US"
        try:
            transcript = listen_and_transcribe(lang_code)
        except Exception as exc:
            print(f"Voice input error: {exc}")
            return
        if transcript:
            self._send_to_chat(transcript)


class TasksPage(ctk.CTkFrame):
    """Tasks tab: create, filter, complete, sub‑task, delete, import/export."""

    def __init__(self, master, chat=None, status_callback=None, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self._chat = chat
        self._status = status_callback or (lambda text: None)
        self._build_ui()
        self.refresh()

    def _build_ui(self):
        bar = ctk.CTkFrame(
            self,
            corner_radius=RADIUS,
            fg_color=[CARD, CARD_DARK],
            border_width=1,
            border_color=[CARD_BORDER, CARD_BORDER_DARK],
        )
        bar.pack(fill="x", padx=2, pady=(0, 6))

        row = ctk.CTkFrame(bar, fg_color="transparent")
        row.pack(fill="x", padx=8, pady=(6, 2))
        ctk.CTkButton(row, text="＋ New Task", width=104, command=self._new_task, **_primary_button_kwargs()).pack(side="left", padx=(0, 6))
        ctk.CTkButton(row, text="From Last Reply", width=124, command=self._create_task_from_chat, **_soft_button_kwargs()).pack(side="left", padx=(0, 6))
        ctk.CTkButton(row, text="Export", width=76, command=self._export_tasks, **_soft_button_kwargs()).pack(side="left", padx=(0, 6))
        ctk.CTkButton(row, text="Import", width=76, command=self._import_tasks, **_soft_button_kwargs()).pack(side="left", padx=(0, 6))
        ctk.CTkButton(
            row, text="Clear All", width=80, command=self._clear_all_tasks, **_danger_button_kwargs()
        ).pack(side="left")

        filt = ctk.CTkFrame(bar, fg_color="transparent")
        filt.pack(fill="x", padx=8, pady=(2, 6))
        self.filter_completed_var = ctk.StringVar(value="all")
        ctk.CTkOptionMenu(
            filt, values=["all", "incomplete", "completed"], variable=self.filter_completed_var,
            command=lambda _=None: self.refresh(), width=104, **_option_menu_kwargs(),
        ).pack(side="left", padx=(0, 6))
        self.filter_priority_var = ctk.StringVar(value="all")
        ctk.CTkOptionMenu(
            filt, values=["all", "high", "medium", "low"], variable=self.filter_priority_var,
            command=lambda _=None: self.refresh(), width=96, **_option_menu_kwargs(),
        ).pack(side="left", padx=(0, 6))
        self.filter_recurrence_var = ctk.StringVar(value="all")
        ctk.CTkOptionMenu(
            filt, values=["all", "recurring", "one-off"], variable=self.filter_recurrence_var,
            command=lambda _=None: self.refresh(), width=96, **_option_menu_kwargs(),
        ).pack(side="left", padx=(0, 6))
        self.task_search_entry = ctk.CTkEntry(filt, placeholder_text="Search tasks…", width=160, **_entry_kwargs())
        self.task_search_entry.pack(side="left", padx=(0, 6))
        self.task_search_entry.bind("<Return>", lambda _e: self.refresh())
        ctk.CTkButton(filt, text="Filter", width=68, command=self.refresh, **_soft_button_kwargs()).pack(side="left")

        self.task_frame = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.task_frame.pack(fill="both", expand=True, padx=2)

    # -- data ---------------------------------------------------------------
    def _get_filtered_tasks(self) -> List[Dict[str, Any]]:
        try:
            tm = TaskManager()
            completed_filter = self.filter_completed_var.get()
            priority_filter = self.filter_priority_var.get()
            recurrence_filter = self.filter_recurrence_var.get()
            search_text = self.task_search_entry.get().strip()
            completed = None if completed_filter == "all" else (completed_filter == "completed")
            priority = None if priority_filter == "all" else priority_filter
            recurrence = None if recurrence_filter == "all" else (recurrence_filter == "recurring")
            return tm.filter_tasks(
                completed=completed,
                priority=priority,
                search_text=search_text or None,
                recurrence=recurrence,
            )
        except Exception as exc:
            print(f"Error filtering tasks: {exc}")
            try:
                return TaskManager().list_tasks()
            except Exception:
                return []

    def refresh(self):
        for widget in self.task_frame.winfo_children():
            try:
                widget.destroy()
            except Exception:
                pass
        try:
            tasks = self._get_filtered_tasks()
        except Exception as exc:
            print(f"Failed to load tasks: {exc}")
            tasks = []
        if not tasks:
            ctk.CTkLabel(
                self.task_frame, text="No tasks match the current filter.",
                text_color=[TEXT_MUTED, TEXT_MUTED_DARK],
            ).pack(pady=14)
            return
        for task in tasks:
            self._render_task_row(task)

    def _render_task_row(self, task: Dict[str, Any]):
        title = task.get("title", "(no title)")
        desc = task.get("description", "") or ""
        priority = task.get("priority")
        tags = task.get("tags", []) or []
        due_date = task.get("due_date")

        parts = [f"• {title}"]
        if desc:
            snippet = desc[:120] + ("…" if len(desc) > 120 else "")
            parts.append(f": {snippet}")
        if priority:
            icon, _ = PRIORITY_ICONS.get(str(priority).lower(), ("⚪", None))
            parts.append(f"{icon} [{str(priority).title()}]")
        if tags:
            parts.append(f"[Tags: {', '.join(tags)}]")
        recurrence = task.get("recurrence")
        if recurrence:
            freq = str(recurrence.get("frequency", "")).title()
            interval = recurrence.get("interval", 1)
            if interval and interval > 1:
                parts.append(f"[Repeat: Every {interval} {freq.lower()}]")
            elif freq:
                parts.append(f"[Repeat: {freq}]")

        is_overdue = False
        if due_date and not task.get("completed", False):
            try:
                if datetime.strptime(due_date, "%Y-%m-%d").date() < datetime.now().date():
                    is_overdue = True
            except ValueError:
                pass

        label_text = " ".join(parts)
        if is_overdue:
            label_text = f"⚠️ {label_text}"

        task_id = task.get("id")
        row = ctk.CTkFrame(self.task_frame, **_row_kwargs())
        row.pack(fill="x", padx=4, pady=2)
        completed = bool(task.get("completed", False))
        var = ctk.BooleanVar(value=completed)
        ctk.CTkCheckBox(
            row, variable=var, fg_color=[ACCENT, ACCENT], border_color=[ACCENT, ACCENT],
            command=lambda tid=task_id, v=var: self._toggle_completed(tid, v.get()),
        ).pack(side="left", padx=2)
        ctk.CTkLabel(
            row, text=label_text, wraplength=560, anchor="w",
            text_color=["#FF453A", "#FF453A"] if is_overdue else None,
        ).pack(side="left", fill="x", expand=True)
        ctk.CTkButton(row, text="Sub-task", width=72, command=lambda tid=task_id: self._add_subtask(tid), **_soft_button_kwargs()).pack(side="right", padx=2)
        ctk.CTkButton(row, text="Delete", width=62, command=lambda tid=task_id: self._delete_task(tid), **_soft_danger_button_kwargs()).pack(side="right", padx=2)

    # -- actions ------------------------------------------------------------
    def _new_task(self):
        def save(fields: Dict[str, Any]):
            try:
                TaskManager().add_task(
                    title=fields["title"],
                    description=fields["description"],
                    due_date=fields["due_date"],
                    priority=fields["priority"],
                    tags=fields["tags"],
                )
                self._status("Task created.")
                self.refresh()
            except Exception as exc:
                print(f"Failed to create task: {exc}")

        TaskDialog(self.winfo_toplevel(), save)

    def _create_task_from_chat(self):
        if not self._chat:
            return
        last_assistant = None
        for msg in reversed(getattr(self._chat, "history", []) or []):
            if msg.get("role") == "assistant":
                last_assistant = msg.get("content")
                break
        if not last_assistant:
            self._status("No assistant message to create a task from.")
            return
        try:
            TaskManager().add_task_from_text(last_assistant)
            self._status("Task created from last assistant response.")
            self.refresh()
        except Exception as exc:
            print(f"Task creation failed: {exc}")

    def _toggle_completed(self, task_id: Optional[str], desired: bool):
        try:
            tm = TaskManager()
            ok = _mutate_task_by_id(tm, task_id, lambda t: t.__setitem__("completed", desired))
            if not ok:
                print("Task not found for completion toggle.")
        except Exception as exc:
            print(f"Failed to toggle task: {exc}")
        self.refresh()

    def _add_subtask(self, task_id: Optional[str]):
        dialog = ctk.CTkInputDialog(text="Sub-task title:", title="Add Sub-task")
        title = dialog.get_input()
        if not title or not title.strip():
            return
        try:
            tm = TaskManager()
            idx = _find_task_index(tm, task_id)
            if idx < 0:
                idx = _find_parent_index(tm, task_id)
            if idx >= 0:
                tm.add_subtask(idx, title.strip(), "")
            else:
                print("Could not find a parent task for the sub-task.")
        except Exception as exc:
            print(f"Failed to add sub-task: {exc}")
        self.refresh()

    def _delete_task(self, task_id: Optional[str]):
        try:
            if not _delete_task_by_id(TaskManager(), task_id):
                print("Task not found for deletion.")
        except Exception as exc:
            print(f"Failed to delete task: {exc}")
        self.refresh()

    def _clear_all_tasks(self):
        try:
            TaskManager().clear_all()
            self._status("All tasks cleared.")
            self.refresh()
        except Exception as exc:
            print(f"Failed to clear tasks: {exc}")

    def _export_tasks(self):
        try:
            tm = TaskManager()
            if not tm.list_tasks():
                self._status("No tasks to export.")
                return
            path = tm.export_tasks(fmt="md")
            self._status(f"Tasks exported to {path.name}")
            print(f"Tasks exported to {path}")
        except Exception as exc:
            print(f"Failed to export tasks: {exc}")

    def _import_tasks(self):
        path = open_file(
            title="Select tasks file",
            filetypes=[("Markdown", "*.md"), ("JSON", "*.json"), ("CSV", "*.csv"), ("XML", "*.xml"), ("All files", "*.*")],
        )
        if not path:
            return
        try:
            TaskManager().import_tasks(Path(path))
            self._status("Tasks imported.")
            self.refresh()
        except Exception as exc:
            print(f"Failed to import tasks: {exc}")


class RemindersPage(ctk.CTkFrame):
    """Reminders tab: add, list, link/unlink, delete, and 60s polling."""

    def __init__(self, master, status_callback=None, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self._status = status_callback or (lambda text: None)
        self._build_ui()
        self.refresh()
        self.after(60_000, self._poll_reminders)

    def _build_ui(self):
        bar = ctk.CTkFrame(
            self,
            corner_radius=RADIUS,
            fg_color=[CARD, CARD_DARK],
            border_width=1,
            border_color=[CARD_BORDER, CARD_BORDER_DARK],
        )
        bar.pack(fill="x", padx=2, pady=(0, 6))
        row = ctk.CTkFrame(bar, fg_color="transparent")
        row.pack(fill="x", padx=8, pady=6)
        ctk.CTkButton(row, text="＋ Add Reminder", width=124, command=self._add_reminder, **_primary_button_kwargs()).pack(side="left", padx=(0, 6))
        ctk.CTkButton(row, text="Refresh", width=84, command=self.refresh, **_soft_button_kwargs()).pack(side="left", padx=(0, 10))
        self.status_label = ctk.CTkLabel(row, text="", text_color=[TEXT_MUTED, TEXT_MUTED_DARK])
        self.status_label.pack(side="left")

        self.reminder_frame = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.reminder_frame.pack(fill="both", expand=True, padx=2)

    def refresh(self):
        for widget in self.reminder_frame.winfo_children():
            try:
                widget.destroy()
            except Exception:
                pass
        try:
            reminders = reminder_manager.get_all()
        except Exception as exc:
            print(f"Failed to load reminders: {exc}")
            reminders = []
        if not reminders:
            ctk.CTkLabel(
                self.reminder_frame, text="No reminders set.",
                text_color=[TEXT_MUTED, TEXT_MUTED_DARK],
            ).pack(pady=14)
            return
        try:
            task_manager = TaskManager()
        except Exception:
            task_manager = None
        for reminder in reminders:
            self._render_reminder_row(reminder, task_manager)

    def _render_reminder_row(self, reminder: Dict[str, Any], task_manager):
        msg = reminder.get("message", "")
        remind_at = reminder.get("remind_at", "")
        linked_task_id = reminder.get("linked_task_id")

        time_str = ""
        if remind_at:
            try:
                dt = datetime.fromisoformat(remind_at.replace("Z", "+00:00"))
                time_str = dt.strftime("%Y-%m-%d %H:%M")
            except Exception:
                time_str = remind_at
        reminder_text = f"[{time_str}] {msg}" if time_str else msg

        row = ctk.CTkFrame(self.reminder_frame, **_row_kwargs())
        row.pack(fill="x", padx=4, pady=2)
        ctk.CTkLabel(row, text=reminder_text, wraplength=430, anchor="w").pack(side="left", fill="x", expand=True, padx=2)

        if linked_task_id:
            if task_manager:
                task = task_manager.get_task_by_id(linked_task_id)
                if task:
                    task_title = task.get("title", "")
                    snippet = (task.get("description", "") or "")[:100]
                    if len(task.get("description", "") or "") > 100:
                        snippet += "..."
                    task_lbl = ctk.CTkLabel(row, text=f"🔗 {task_title}: {snippet}", wraplength=200, anchor="w", text_color=["#1F6AA5", "#DCE4EE"])
                    task_lbl.pack(side="left", padx=10)
                else:
                    ctk.CTkLabel(row, text="🔗 [Deleted Task]", text_color=["#FF453A", "#FF453A"]).pack(side="left", padx=10)
            else:
                ctk.CTkLabel(row, text="🔗 [Task]", text_color=["#FF453A", "#FF453A"]).pack(side="left", padx=10)

        rem_id = reminder.get("id")

        def _unlink():
            try:
                reminder_manager.unlink_reminder_from_task(rem_id)
            except Exception as exc:
                print(f"Failed to unlink reminder: {exc}")
            self.refresh()

        def _delete():
            try:
                reminder_manager.remove_reminder(rem_id)
            except Exception as exc:
                print(f"Failed to delete reminder: {exc}")
            self.refresh()

        def show_context_menu(event):
            menu = tk.Menu(self, tearoff=0)
            if linked_task_id:
                menu.add_command(label="Unlink Task", command=_unlink)
            menu.add_command(label="Delete Reminder", command=_delete)
            try:
                menu.tk_popup(event.x_root, event.y_root)
            finally:
                menu.grab_release()

        row.bind("<Button-3>", show_context_menu)
        ctk.CTkButton(row, text="Delete", width=62, command=_delete, **_soft_danger_button_kwargs()).pack(side="right", padx=2)

    def _add_reminder(self):
        def save(fields: Dict[str, Any]):
            try:
                rid = reminder_manager.add_reminder(fields["message"], fields["remind_at"])
                if fields.get("task_id"):
                    reminder_manager.link_reminder_to_task(rid, fields["task_id"])
                self.status_label.configure(text="Reminder set.")
                self._status("Reminder set.")
                self.refresh()
            except Exception as exc:
                print(f"Failed to add reminder: {exc}")

        ReminderDialog(self.winfo_toplevel(), save)

    def _poll_reminders(self):
        try:
            due = reminder_manager.due_reminders()
            for r in due:
                msg = r.get("message", "Reminder")
                self.status_label.configure(text=f"Reminder: {msg}")
                self._status(f"Reminder: {msg}")
                print(f"REMINDER: {msg}")
                reminder_manager.remove_reminder(r["id"])
            if due:
                self.refresh()
        except Exception as exc:
            print(f"Reminder poll failed: {exc}")
        self.after(60_000, self._poll_reminders)


class NotesPage(ctk.CTkFrame):
    """Notes tab: create and delete quick notes."""

    def __init__(self, master, status_callback=None, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self._status = status_callback or (lambda text: None)
        self._build_ui()
        self.refresh()

    def _build_ui(self):
        bar = ctk.CTkFrame(
            self,
            corner_radius=RADIUS,
            fg_color=[CARD, CARD_DARK],
            border_width=1,
            border_color=[CARD_BORDER, CARD_BORDER_DARK],
        )
        bar.pack(fill="x", padx=2, pady=(0, 6))
        row = ctk.CTkFrame(bar, fg_color="transparent")
        row.pack(fill="x", padx=8, pady=6)
        ctk.CTkButton(row, text="＋ Quick Note", width=110, command=self._add_note, **_primary_button_kwargs()).pack(side="left", padx=(0, 6))
        ctk.CTkButton(row, text="Refresh", width=84, command=self.refresh, **_soft_button_kwargs()).pack(side="left")

        self.note_frame = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.note_frame.pack(fill="both", expand=True, padx=2)

    def refresh(self):
        for widget in self.note_frame.winfo_children():
            try:
                widget.destroy()
            except Exception:
                pass
        try:
            notes = NotesManager().list_notes()
        except Exception as exc:
            print(f"Failed to load notes: {exc}")
            notes = []
        if not notes:
            ctk.CTkLabel(
                self.note_frame, text="No notes yet.",
                text_color=[TEXT_MUTED, TEXT_MUTED_DARK],
            ).pack(pady=14)
            return
        for idx, note in enumerate(notes):
            self._render_note_row(idx, note)

    def _render_note_row(self, idx: int, note: Dict[str, Any]):
        title = note.get("title", "(untitled)")
        content = note.get("content", "") or ""
        row = ctk.CTkFrame(self.note_frame, **_row_kwargs())
        row.pack(fill="x", padx=4, pady=2)
        text_col = ctk.CTkFrame(row, fg_color="transparent")
        text_col.pack(side="left", fill="x", expand=True)
        ctk.CTkLabel(text_col, text=title, anchor="w", font=ctk.CTkFont(size=13, weight="bold")).pack(fill="x")
        if content:
            preview = content[:160] + ("…" if len(content) > 160 else "")
            ctk.CTkLabel(
                text_col, text=preview, anchor="w", wraplength=560,
                text_color=[TEXT_MUTED, TEXT_MUTED_DARK],
            ).pack(fill="x")
        ctk.CTkButton(
            row, text="Delete", width=62,
            command=lambda i=idx: self._delete_note(i), **_soft_danger_button_kwargs(),
        ).pack(side="right", padx=2)

    def _add_note(self):
        def save(fields: Dict[str, Any]):
            try:
                NotesManager().add_note(fields["title"], fields["content"])
                self._status(f"Note saved: {fields['title']}")
                self.refresh()
            except Exception as exc:
                print(f"Failed to save note: {exc}")

        NoteDialog(self.winfo_toplevel(), save)

    def _delete_note(self, index: int):
        try:
            NotesManager().delete_note(index)
            self.refresh()
        except Exception as exc:
            print(f"Failed to delete note: {exc}")


class AnalyticsPage(ctk.CTkFrame):
    """Analytics tab: daily usage stats plus the live session telemetry receiver.

    ``update_telemetry`` is registered with the :class:`ChatPanel` (via
    ``register_sidebar``) so live message/character counters flow here.
    """

    def __init__(self, master, status_callback=None, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self._chat = None
        self._status = status_callback or (lambda text: None)
        self._build_ui()
        self.refresh_daily()

    def _build_ui(self):
        grid = ctk.CTkFrame(self, fg_color="transparent")
        grid.pack(fill="both", expand=True, padx=2, pady=2)
        grid.columnconfigure(0, weight=1)
        grid.columnconfigure(1, weight=1)
        grid.rowconfigure(0, weight=1)

        # Daily card
        daily = ctk.CTkFrame(
            grid, corner_radius=RADIUS,
            fg_color=[CARD, CARD_DARK], border_width=1, border_color=[CARD_BORDER, CARD_BORDER_DARK],
        )
        daily.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        ctk.CTkLabel(daily, text="Today", font=ctk.CTkFont(size=16, weight="bold"), anchor="w").pack(fill="x", padx=16, pady=(14, 2))
        ctk.CTkLabel(
            daily, text="Persistent usage stats", anchor="w",
            text_color=[TEXT_MUTED, TEXT_MUTED_DARK],
        ).pack(fill="x", padx=16, pady=(0, 10))
        self.msg_label = self._stat_row(daily, "Messages", "0")
        self.char_label = self._stat_row(daily, "Characters", "0")
        self.cost_label = self._stat_row(daily, "Estimated cost", "$0.0000")
        ctk.CTkButton(daily, text="Refresh", width=90, command=self.refresh_daily, **_soft_button_kwargs()).pack(pady=12)

        # Session card
        session = ctk.CTkFrame(
            grid, corner_radius=RADIUS,
            fg_color=[CARD, CARD_DARK], border_width=1, border_color=[CARD_BORDER, CARD_BORDER_DARK],
        )
        session.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        ctk.CTkLabel(session, text="Current session", font=ctk.CTkFont(size=16, weight="bold"), anchor="w").pack(fill="x", padx=16, pady=(14, 2))
        ctk.CTkLabel(
            session, text="Live telemetry from the chat", anchor="w",
            text_color=[TEXT_MUTED, TEXT_MUTED_DARK],
        ).pack(fill="x", padx=16, pady=(0, 10))
        self.session_msg_label = self._stat_row(session, "Messages", "0")
        self.session_char_label = self._stat_row(session, "Characters", "0")
        self.session_time_label = self._stat_row(session, "Session time", "0s")
        self.avg_response_label = self._stat_row(session, "Avg response", "0.0s")
        self.error_count_label = self._stat_row(session, "Errors", "0")
        ctk.CTkButton(session, text="Reset", width=90, command=self._reset_session, **_soft_button_kwargs()).pack(pady=12)

    def _stat_row(self, parent, title: str, value: str) -> ctk.CTkLabel:
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", padx=16, pady=4)
        ctk.CTkLabel(row, text=title, text_color=[TEXT_MUTED, TEXT_MUTED_DARK], anchor="w").pack(side="left")
        value_lbl = ctk.CTkLabel(row, text=value, font=ctk.CTkFont(size=13, weight="bold"), anchor="e")
        value_lbl.pack(side="right")
        return value_lbl

    def set_chat(self, chat):
        self._chat = chat

    def update_telemetry(
        self,
        msg_count: int,
        char_count: int,
        session_seconds: int,
        avg_response: Optional[float] = None,
        error_count: Optional[int] = None,
    ):
        """Telemetry receiver called by :class:`ChatPanel`."""
        try:
            self.session_msg_label.configure(text=f"{msg_count}")
            self.session_char_label.configure(text=f"{char_count}")
            self.session_time_label.configure(text=f"{session_seconds}s")
            if avg_response is not None:
                self.avg_response_label.configure(text=f"{avg_response:.1f}s")
            if error_count is not None:
                self.error_count_label.configure(text=f"{error_count}")
        except Exception as exc:  # pragma: no cover - defensive
            print(f"Failed to update telemetry labels: {exc}")

    def refresh_daily(self):
        try:
            today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
            stats = get_daily_stats(today)
            msgs = stats.get("messages", 0)
            chars = stats.get("chars", 0)
            tokens = chars / 4  # rough estimate: 1 token ≈ 4 characters
            cost = 0.0
            try:
                from ai_assistant.config import TOKEN_PRICING

                settings = SettingsService(Database())
                model = settings.get("selected_model", ANTHROPIC_MODEL)
                price_per_1k = TOKEN_PRICING.get(model, 0.0)
                cost = (tokens / 1000) * price_per_1k
            except Exception:
                cost = 0.0
            self.msg_label.configure(text=f"{msgs}")
            self.char_label.configure(text=f"{chars}")
            self.cost_label.configure(text=f"${cost:.4f}")
        except Exception as exc:
            print(f"Failed to refresh daily stats: {exc}")

    def _reset_session(self):
        if self._chat:
            try:
                if hasattr(self._chat, "reset_telemetry"):
                    self._chat.reset_telemetry()
                if hasattr(self._chat, "reset_extended_metrics"):
                    self._chat.reset_extended_metrics()
            except Exception as exc:
                print(f"Failed to reset telemetry: {exc}")
        self.update_telemetry(0, 0, 0, avg_response=0.0, error_count=0)
        self._status("Session telemetry reset.")


class SettingsPage(ctk.CTkFrame):
    """Settings tab: theme, model, voice language, TTS and template management."""

    def __init__(self, master, voice_lang_var: Optional[ctk.StringVar], status_callback=None,
                 on_templates_refresh=None, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self._chat = None
        self._voice_lang_var = voice_lang_var
        self._status = status_callback or (lambda text: None)
        self._on_templates_refresh = on_templates_refresh
        self._template_dialog = None
        self._build_ui()
        self._load_persisted_settings()

    def _build_ui(self):
        card = ctk.CTkFrame(
            self, corner_radius=RADIUS,
            fg_color=[CARD, CARD_DARK], border_width=1, border_color=[CARD_BORDER, CARD_BORDER_DARK],
        )
        card.pack(fill="x", padx=2, pady=2)

        ctk.CTkLabel(card, text="Appearance & model", font=ctk.CTkFont(size=16, weight="bold"), anchor="w").pack(
            fill="x", padx=16, pady=(14, 8)
        )

        self.theme_switch = ctk.CTkSwitch(card, text="Dark mode", command=self._toggle_theme, progress_color=[ACCENT, ACCENT])
        self.theme_switch.pack(fill="x", padx=16, pady=6)

        model_row = ctk.CTkFrame(card, fg_color="transparent")
        model_row.pack(fill="x", padx=16, pady=6)
        ctk.CTkLabel(model_row, text="Model:", anchor="w").pack(side="left")
        self.model_var = ctk.StringVar(value=list(MODEL_MAP.keys())[0])
        self.model_dropdown = ctk.CTkOptionMenu(
            model_row, values=list(MODEL_MAP.keys()), variable=self.model_var,
            command=self._model_changed, width=160, **_option_menu_kwargs(),
        )
        self.model_dropdown.pack(side="left", padx=8)

        voice_row = ctk.CTkFrame(card, fg_color="transparent")
        voice_row.pack(fill="x", padx=16, pady=6)
        ctk.CTkLabel(voice_row, text="Voice language:", anchor="w").pack(side="left")
        self.voice_lang_dropdown = ctk.CTkOptionMenu(
            voice_row, values=VOICE_LANGUAGES, variable=self._voice_lang_var, width=120, **_option_menu_kwargs(),
        )
        self.voice_lang_dropdown.pack(side="left", padx=8)

        self.tts_switch = ctk.CTkSwitch(card, text="Speak AI replies (TTS)", command=self._toggle_tts, progress_color=[ACCENT, ACCENT])
        self.tts_switch.pack(fill="x", padx=16, pady=6)

        # Color-scheme picker: dropdown + circular swatches + live gradient preview.
        scheme_row = ctk.CTkFrame(card, fg_color="transparent")
        scheme_row.pack(fill="x", padx=16, pady=6)
        ctk.CTkLabel(scheme_row, text="Color scheme:", anchor="w").pack(side="left")
        self._scheme_var = ctk.StringVar(value=theme_store.current().label)
        ctk.CTkOptionMenu(
            scheme_row, values=[SCHEMES[k].label for k in SCHEMES], variable=self._scheme_var,
            command=self._scheme_changed, width=130, **_option_menu_kwargs(),
        ).pack(side="left", padx=8)
        for key in SCHEMES:
            ctk.CTkButton(
                scheme_row, text="", width=24, height=24, corner_radius=12,
                fg_color=SCHEMES[key].accent, hover_color=SCHEMES[key].accent_hover,
                command=lambda k=key: self._select_scheme(k),
            ).pack(side="left", padx=3)
        self._scheme_preview = tk.Canvas(scheme_row, height=24, highlightthickness=0, bd=0)
        self._scheme_preview.pack(side="left", fill="x", expand=True, padx=(10, 0))
        self._scheme_preview.bind("<Configure>", lambda _e: self._refresh_scheme_preview())

        tmpl_row = ctk.CTkFrame(card, fg_color="transparent")
        tmpl_row.pack(fill="x", padx=16, pady=(6, 14))
        ctk.CTkButton(tmpl_row, text="Manage Prompt Templates", width=190, command=self._manage_templates, **_primary_button_kwargs()).pack(side="left")

    def attach_chat(self, chat):
        self._chat = chat

    def _load_persisted_settings(self):
        """Sync switch/dropdown state with persisted settings (theme already applied by app.py)."""
        try:
            settings = SettingsService(Database())
            mode = settings.get("appearance_mode")
            if mode == "dark":
                self.theme_switch.select()
            else:
                self.theme_switch.deselect()
            model_id = settings.get("selected_model")
            if model_id:
                for name, mid in MODEL_MAP.items():
                    if mid == model_id:
                        self.model_var.set(name)
                        break
            tts_enabled = settings.get("tts_enabled", "0")
            if tts_enabled == "1":
                self.tts_switch.select()
            else:
                self.tts_switch.deselect()
        except Exception as exc:
            print(f"Failed to load persisted UI settings: {exc}")

    def _toggle_theme(self):
        new_mode = "dark" if self.theme_switch.get() else "light"
        try:
            from ..theme_manager import apply_theme

            apply_theme(new_mode)
        except Exception as exc:
            print(f"Failed to apply theme: {exc}")
        try:
            SettingsService(Database()).set("appearance_mode", new_mode)
        except Exception as exc:
            print(f"Failed to persist appearance mode: {exc}")

    def _model_changed(self, selection: str):
        model_id = MODEL_MAP.get(selection)
        if self._chat and model_id:
            self._chat.set_model(model_id)
        try:
            SettingsService(Database()).set("selected_model", model_id)
        except Exception as exc:
            print(f"Failed to persist selected model: {exc}")

    def _toggle_tts(self):
        enabled = self.tts_switch.get()
        try:
            SettingsService(Database()).set("tts_enabled", "1" if enabled else "0")
        except Exception as exc:
            print(f"Failed to persist TTS setting: {exc}")

    # -- color schemes --------------------------------------------------------
    def _select_scheme(self, key: str):
        """Swatch-button shortcut: sync the dropdown and apply immediately."""
        if key not in SCHEMES:
            return
        self._scheme_var.set(SCHEMES[key].label)
        self._scheme_changed(SCHEMES[key].label)

    def _scheme_changed(self, _label: str):
        """Apply the chosen color combination live across the whole app."""
        label = self._scheme_var.get()
        key = next((k for k, scheme in SCHEMES.items() if scheme.label == label), None)
        if not key:
            return
        changed = theme_store.apply(key, notify=False)
        if not changed:
            return
        # Regenerate the CustomTkinter theme so unstyled widgets (chat send
        # button, entries, dropdowns) follow the new accent too.
        try:
            from ..theme_manager import apply_theme

            apply_theme(ctk.get_appearance_mode())
        except Exception as exc:
            print(f"Failed to re-apply theme after scheme change: {exc}")
        self._refresh_scheme_preview()
        # Notify listeners LAST – this rebuilds the pages, including this one.
        theme_store.notify()

    def _refresh_scheme_preview(self):
        """Paint the gradient strip that previews the active scheme."""
        canvas = getattr(self, "_scheme_preview", None)
        if canvas is None:
            return
        try:
            width = canvas.winfo_width()
            height = canvas.winfo_height()
            if width < 2 or height < 2:
                return
            scheme = theme_store.current()
            if str(ctk.get_appearance_mode()).lower() == "dark":
                top, bottom = scheme.grad_dark_top, scheme.grad_dark_bottom
            else:
                top, bottom = scheme.grad_light_top, scheme.grad_light_bottom
            canvas.delete("all")
            canvas.configure(bg=top)
            for index in range(height):
                ratio = index / max(height - 1, 1)
                color = mix_hex(top, bottom, ratio)
                canvas.create_rectangle(0, index, width, index + 1, outline=color, fill=color)
        except Exception:
            pass

    def _manage_templates(self):
        try:
            if not hasattr(self, "_template_dialog") or not self._template_dialog.winfo_exists():
                self._template_dialog = TemplateManagerDialog(self.winfo_toplevel())
                self._template_dialog.bind("<Destroy>", lambda _e: self._on_templates_closed())
            else:
                self._template_dialog.focus()
        except Exception as exc:
            print(f"Failed to open template manager: {exc}")

    def _on_templates_closed(self):
        if self._on_templates_refresh:
            try:
                self._on_templates_refresh()
            except Exception as exc:
                print(f"Failed to refresh templates: {exc}")


# ---------------------------------------------------------------------------
# Main dashboard
# ---------------------------------------------------------------------------
class UnifiedDashboard(ctk.CTkFrame):
    """Single tabbed interface that controls every ThinkWell feature.

    Drop‑in replacement for :class:`~ai_assistant.gui.view.dashboard_view.DashboardView`:
    accepts the same ``parent`` and exposes a ``.chat`` attribute.
    """

    TABS = [
        ("chat", "💬  Chat"),
        ("tasks", "✅  Tasks"),
        ("reminders", "⏰  Reminders"),
        ("notes", "📝  Notes"),
        ("pomodoro", "🍅  Pomodoro"),
        ("analytics", "📊  Analytics"),
        ("settings", "⚙️  Settings"),
    ]

    def __init__(self, parent, **kwargs):
        super().__init__(parent, corner_radius=RADIUS, fg_color="transparent", **kwargs)
        self._current_tab: Optional[str] = None
        self._pages: Dict[str, ctk.CTkFrame] = {}
        self._nav_buttons: Dict[str, ctk.CTkButton] = {}
        self._voice_lang_var = ctk.StringVar(value="en-US")
        self._build_header()
        self._build_gradient_strip()
        self._build_body()
        # Wire the shared chat panel into the other pages.
        self._chat = self._pages["chat"].chat_panel
        # Repaint gradients and rebuild pages when the scheme / mode changes.
        theme_store.register_listener(self._on_scheme_change)
        try:
            from ..theme_manager import register_mode_listener

            register_mode_listener(self._on_mode_change)
        except Exception as exc:
            print(f"Failed to register mode listener: {exc}")
        self._show_tab("chat")

    @property
    def chat(self):
        """The shared :class:`ChatPanel` (used by ``gui/app.py``)."""
        return self._chat

    # -- header -------------------------------------------------------------
    def _build_header(self):
        self.header = ctk.CTkFrame(self, height=56, corner_radius=0, fg_color="transparent")
        self.header.pack(fill="x", padx=4, pady=(6, 0))

        traffic_lights = ctk.CTkFrame(self.header, fg_color="transparent", corner_radius=0)
        traffic_lights.pack(side="left", padx=(18, 10), pady=16)
        for color in ("#FF5F57", "#FFBD2E", "#28C840"):
            ctk.CTkLabel(traffic_lights, text="", width=12, height=12, corner_radius=6, fg_color=color).pack(
                side="left", padx=(0, 7)
            )

        title_stack = ctk.CTkFrame(self.header, fg_color="transparent", corner_radius=0)
        title_stack.pack(side="left", fill="y", pady=(8, 6))
        ctk.CTkLabel(title_stack, text="ThinkWell", font=ctk.CTkFont(size=20, weight="bold"), anchor="w").pack(fill="x")
        ctk.CTkLabel(
            title_stack, text="Unified workspace", font=ctk.CTkFont(size=11),
            text_color=[TEXT_MUTED, TEXT_MUTED_DARK], anchor="w",
        ).pack(fill="x")

        self._status_label = ctk.CTkLabel(
            self.header, text="", text_color=[TEXT_MUTED, TEXT_MUTED_DARK], anchor="e",
        )
        self._status_label.pack(side="right", padx=(0, 18))

    def _set_status(self, text: str):
        try:
            self._status_label.configure(text=text)
        except Exception:
            pass

    # -- gradient accent strip ------------------------------------------------
    def _build_gradient_strip(self):
        """Thin gradient ribbon under the header, repainted with the scheme."""
        self._gradient_strip = tk.Canvas(self, height=4, highlightthickness=0, bd=0)
        self._gradient_strip.pack(fill="x", padx=22, pady=(0, 4))
        self._gradient_strip.bind("<Configure>", lambda _e: self._refresh_gradient_strip())

    def _refresh_gradient_strip(self):
        canvas = getattr(self, "_gradient_strip", None)
        if canvas is None:
            return
        try:
            width = canvas.winfo_width()
            height = canvas.winfo_height()
            if width < 2 or height < 2:
                return
            scheme = theme_store.current()
            if str(ctk.get_appearance_mode()).lower() == "dark":
                top, bottom = scheme.accent, mix_hex(scheme.accent, "#000000", 0.55)
            else:
                top, bottom = scheme.accent, mix_hex(scheme.accent, "#FFFFFF", 0.35)
            canvas.delete("all")
            canvas.configure(bg=top)
            for index in range(height):
                ratio = index / max(height - 1, 1)
                color = mix_hex(top, bottom, ratio)
                canvas.create_rectangle(0, index, width, index + 1, outline=color, fill=color)
        except Exception:
            pass

    # -- scheme / mode change handling -----------------------------------------
    def _on_scheme_change(self, _scheme=None):
        """Rebuild the pages so every widget picks up the new combination."""
        _refresh_palette()
        self._refresh_gradient_strip()
        self._rebuild_pages()

    def _on_mode_change(self, _mode=None):
        self._refresh_gradient_strip()

    def _rebuild_pages(self):
        """Recreate the scheme‑dependent pages.

        The chat panel (history included) and the running pomodoro timer
        survive the swap – only the surrounding chrome is repainted.
        """
        for key in ("tasks", "reminders", "notes", "analytics", "settings"):
            page = self._pages.pop(key, None)
            if page is not None:
                try:
                    page.destroy()
                except Exception:
                    pass
        chat_page = self._pages.get("chat")
        if chat_page is not None:
            chat_page.rebuild_toolbar(before=chat_page.chat_panel)
        self._build_pages()
        self._show_tab(self._current_tab or "chat")

    # -- body ---------------------------------------------------------------
    def _build_body(self):
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=18, pady=(8, 18))

        rail = ctk.CTkFrame(
            body, width=172, corner_radius=RADIUS,
            fg_color=[CARD, CARD_DARK], border_width=1, border_color=[CARD_BORDER, CARD_BORDER_DARK],
        )
        rail.pack(side="left", fill="y", padx=(0, 14))
        rail.pack_propagate(False)

        ctk.CTkLabel(
            rail, text="Navigation", font=ctk.CTkFont(size=12, weight="bold"), anchor="w",
            text_color=[TEXT_MUTED, TEXT_MUTED_DARK],
        ).pack(fill="x", padx=12, pady=(12, 6))

        for key, label in self.TABS:
            btn = ctk.CTkButton(
                rail, text=label, anchor="w", height=38, corner_radius=BUTTON_RADIUS, fg_color="transparent",
                text_color=[TEXT_MUTED, TEXT_MUTED_DARK],
                command=lambda k=key: self._show_tab(k),
            )
            btn.pack(fill="x", padx=8, pady=2)
            self._nav_buttons[key] = btn
            try:
                CTkTooltip(btn, message=f"Open {label.split('  ', 1)[-1]}")
            except Exception:
                pass

        self._content = ctk.CTkFrame(body, fg_color="transparent")
        self._content.pack(side="left", fill="both", expand=True)
        self._build_pages()

    def _build_pages(self):
        """Create any missing pages and (re)wire the chat‑dependent links.

        Safe to call repeatedly: existing pages are kept, so a scheme change
        only rebuilds the pages that were destroyed beforehand.
        """
        if "chat" not in self._pages:
            self._pages["chat"] = ChatPage(self._content, self._voice_lang_var, status_callback=self._set_status)
        chat = self._pages["chat"].chat_panel
        if "tasks" not in self._pages:
            self._pages["tasks"] = TasksPage(self._content, chat=chat, status_callback=self._set_status)
        if "reminders" not in self._pages:
            self._pages["reminders"] = RemindersPage(self._content, status_callback=self._set_status)
        if "notes" not in self._pages:
            self._pages["notes"] = NotesPage(self._content, status_callback=self._set_status)
        if "pomodoro" not in self._pages:
            self._pages["pomodoro"] = PomodoroPanel(self._content, fg_color="transparent", border_width=0)
        if "analytics" not in self._pages:
            self._pages["analytics"] = AnalyticsPage(self._content, status_callback=self._set_status)
        if "settings" not in self._pages:
            self._pages["settings"] = SettingsPage(
                self._content, self._voice_lang_var, status_callback=self._set_status,
                on_templates_refresh=self._pages["chat"]._refresh_prompt_templates,
            )
        # Live telemetry from ChatPanel flows into the Analytics tab.
        self._pages["analytics"].set_chat(chat)
        self._pages["settings"].attach_chat(chat)
        try:
            chat.register_sidebar(self._pages["analytics"])
        except Exception as exc:
            print(f"Failed to register telemetry receiver: {exc}")

    def _show_tab(self, key: str):
        if key not in self._pages:
            return
        for page_key, page in self._pages.items():
            if page_key == key:
                page.pack(fill="both", expand=True)
            else:
                page.pack_forget()
        self._current_tab = key
        self._update_nav_highlight()
        # Refresh data‑driven pages when they become visible.
        try:
            if key == "tasks":
                self._pages["tasks"].refresh()
            elif key == "reminders":
                self._pages["reminders"].refresh()
            elif key == "notes":
                self._pages["notes"].refresh()
            elif key == "analytics":
                self._pages["analytics"].refresh_daily()
        except Exception as exc:
            print(f"Failed to refresh '{key}' tab: {exc}")

    def _update_nav_highlight(self):
        for key, btn in self._nav_buttons.items():
            if key == self._current_tab:
                btn.configure(fg_color=[ACCENT_SOFT, ACCENT_SOFT_DARK], text_color=[ACCENT, ACCENT_TEXT_DARK])
            else:
                btn.configure(fg_color="transparent", text_color=[TEXT_MUTED, TEXT_MUTED_DARK])