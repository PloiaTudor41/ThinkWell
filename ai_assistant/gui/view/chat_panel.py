"""ChatPanel UI component (view layer).

Displays the conversation between the user and the AI assistant and provides an input field with a Send button.
Messages appear in rounded bubbles that match the Apple‑inspired theme defined in `gui/themes.py`.
The panel uses the `AIClient` implemented in `ai/ai_client.py` to send the conversation history and stream the assistant's reply back into the UI.
"""

import asyncio
import copy
import customtkinter as ctk
import sys
import threading
import time
from typing import List, Dict, Optional

# Import the AI client – a singleton per ChatPanel instance.
from ai_assistant.ai.ai_client import AIClient
from ai_assistant.ai.memory_manager import load_history, add_message


import pathlib
from ai_assistant.services.settings_service import SettingsService
from ai_assistant.database.database import Database
from ai_assistant.services.telemetry_service import record as record_telemetry
from ..themes import (
    CORNER_RADIUS,
    DARK_PRIMARY,
    DARK_SURFACE_ELEVATED,
    DARK_TEXT,
    DARK_TEXT_MUTED,
    LIGHT_PRIMARY,
    LIGHT_SURFACE_BOTTOM,
    LIGHT_TEXT,
    LIGHT_TEXT_MUTED,
)

try:
    import pyttsx3
except Exception:
    pyttsx3 = None

class ChatPanel(ctk.CTkFrame):
    def __init__(self, master: ctk.CTk, **kwargs):
        super().__init__(master, corner_radius=CORNER_RADIUS, **kwargs)
        self.history: List[Dict[str, str]] = load_history()
        self.ai_client = AIClient()
        # Telemetry counters
        self._msg_count = 0
        self._char_count = 0
        self._start_time = time.time()
        self._pending_template: str | None = None
        self._pending_template_name: str | None = None
        self._system_instruction: str | None = None
        self._template_sticky: bool = False
        self._sidebar: object = None
        # Extended metrics
        self._response_times: List[float] = []
        self._error_count: int = 0
        # Load user preferences (e.g., TTS)
        self._load_user_preferences()
        self._tts_engine = None

        # Layout configuration – use pack for simplicity.
        self.message_frame = ctk.CTkScrollableFrame(
            self,
            fg_color="transparent",
            corner_radius=0,
        )
        self.message_frame.pack(fill="both", expand=True, padx=8, pady=(8, 4))

        # Active template indicator.
        self._template_label = ctk.CTkLabel(
            self,
            text="",
            fg_color="transparent",
            font=ctk.CTkFont(size=11),
            text_color=[LIGHT_TEXT_MUTED, DARK_TEXT_MUTED],
            anchor="w",
        )
        self._template_label.pack(fill="x", padx=12, pady=(0, 2))

        # Input entry and Send button.
        self.input_bar = ctk.CTkFrame(self, fg_color="transparent", corner_radius=0)
        self.input_bar.pack(fill="x", padx=10, pady=(2, 10))
        self.entry = ctk.CTkEntry(
            self.input_bar,
            height=36,
            placeholder_text="Message ThinkWell",
        )
        self.entry.pack(fill="x", side="left", expand=True)
        self.send_btn = ctk.CTkButton(
            self.input_bar,
            text="Send",
            width=88,
            height=36,
            command=self._on_send,
        )
        self.send_btn.pack(side="right", padx=(8, 0))
        if hasattr(self.entry, "bind"):
            # Standard Return for Windows/Linux
            self.entry.bind("<Return>", lambda e: self._on_send())
            # Cmd+Return for macOS (send)
            if sys.platform == "darwin":
                self.entry.bind("<Command-Return>", lambda e: self._on_send())

    def register_sidebar(self, sidebar_obj: object):
        """Store a reference to the sidebar so telemetry can be updated."""
        self._sidebar = sidebar_obj

    def set_pending_template(self, tmpl: str | None):
        """Set a template string that will be prepended to the next user message."""
        self._pending_template = tmpl
        self._pending_template_name = None
        self._system_instruction = None
        self._update_template_indicator()

    def set_template(
        self,
        name: str | None,
        prefix: str | None,
        system: str | None = None,
        *,
        sticky: bool = False,
    ):
        """Configure an active prompt template with optional system instruction."""
        self._pending_template_name = name
        self._pending_template = prefix
        self._system_instruction = system or None
        self._template_sticky = sticky
        self._update_template_indicator()

    def set_template_sticky(self, sticky: bool):
        """Toggle whether the active template persists across messages."""
        self._template_sticky = sticky
        self._update_template_indicator()

    def _update_template_indicator(self):
        if self._pending_template_name:
            suffix = " (active)" if self._template_sticky else " (next message)"
            self._template_label.configure(
                text=f"Template: {self._pending_template_name}{suffix}"
            )
        elif self._pending_template:
            self._template_label.configure(text="Template armed (next message)")
        else:
            self._template_label.configure(text="")

    def reset_telemetry(self):
        """Reset message/character counters and session timer."""
        self._msg_count = 0
        self._char_count = 0
        self._start_time = time.time()
        self._update_sidebar_telemetry()

    def reset_extended_metrics(self):
        """Clear response time and error count lists/counters for telemetry reset."""
        self._response_times = []
        self._error_count = 0

    def _load_user_preferences(self):
        """Load persisted settings such as TTS enable flag.

        The flag is stored as ``"1"``/``"0"`` under the key ``tts_enabled``.
        """
        try:
            db = Database()
            settings = SettingsService(db)
            tts_flag = settings.get("tts_enabled", "0")
            self._tts_enabled = tts_flag == "1"
        except Exception as e:
            print(f"Failed to load user preferences: {e}")
            self._tts_enabled = False

    def _maybe_play_tts(self, text: str):
        """Speak the given text if TTS is enabled and the engine is available.

        The pyttsx3 engine is instantiated lazily on the first use to avoid the
        heavyweight import cost when the feature is disabled.
        """
        if not getattr(self, "_tts_enabled", False) or not pyttsx3:
            return
        try:
            if self._tts_engine is None:
                self._tts_engine = pyttsx3.init()
            self._tts_engine.say(text)
            self._tts_engine.runAndWait()
        except Exception as e:
            print(f"TTS playback failed: {e}")

    def _update_sidebar_telemetry(self):
        """Send current telemetry values to the sidebar if it is registered.
        Includes extended metrics: average response time and error count.
        """
        if self._sidebar and hasattr(self._sidebar, "update_telemetry"):
            elapsed = int(time.time() - self._start_time)
            avg_resp = sum(self._response_times) / len(self._response_times) if self._response_times else 0.0
            self._sidebar.update_telemetry(
                self._msg_count,
                self._char_count,
                elapsed,
                avg_response=avg_resp,
                error_count=self._error_count,
            )

    def filter_messages(self, keyword: str):
        """Show only bubbles that contain the keyword (case‑insensitive)."""
        kw = keyword.lower()
        for widget in self.message_frame.winfo_children():
            try:
                txt = getattr(widget, "_search_text", "")
                if not txt and hasattr(widget, "cget"):
                    txt = widget.cget("text")
                txt = txt.lower()
                if kw in txt:
                    widget.pack(fill="x", pady=5, padx=12)
                else:
                    widget.pack_forget()
            except Exception:
                continue

    def _create_bubble(self, role: str, content: str):
        """Create an empty chat bubble and return ``(row, label)``.

        The label can be updated later (e.g. while streaming a reply) without
        touching any other bookkeeping – use :meth:`_add_message` for
        messages that should also be persisted and counted.
        """
        is_user = role == "user"
        side = "right" if is_user else "left"
        bubble_fg = [LIGHT_PRIMARY, DARK_PRIMARY] if is_user else [
            LIGHT_SURFACE_BOTTOM,
            DARK_SURFACE_ELEVATED,
        ]
        bubble_text = ["#FFFFFF", "#000000"] if is_user else [LIGHT_TEXT, DARK_TEXT]

        row = ctk.CTkFrame(self.message_frame, fg_color="transparent", corner_radius=0)
        row._search_text = content
        row.pack(fill="x", pady=5, padx=12)
        bubble = ctk.CTkFrame(row, corner_radius=16, fg_color=bubble_fg)
        label = ctk.CTkLabel(
            bubble,
            text=content,
            wraplength=560,
            fg_color="transparent",
            text_color=bubble_text,
            justify="left",
            anchor="w",
        )
        label.pack(padx=14, pady=10)
        bubble.pack(side=side)
        if hasattr(self.message_frame, "_children"):
            self.message_frame._children.append(row)
        return row, label

    def _scroll_to_bottom(self):
        """Scroll the message frame to the newest message, if possible."""
        if hasattr(self.message_frame, "update_idletasks"):
            self.message_frame.update_idletasks()
        try:
            if hasattr(self.message_frame, "_canvas"):
                self.message_frame._canvas.yview_moveto(1.0)
            elif hasattr(self.message_frame, "canvas_view"):
                self.message_frame.canvas_view.scroll_to_bottom()
        except Exception:
            pass

    def _add_message(self, role: str, content: str):
        """Add a bubble to the UI, persist it and update telemetry."""
        row, label = self._create_bubble(role, content)
        add_message({"role": role, "content": content})
        self._msg_count += 1
        self._char_count += len(content)
        self._update_sidebar_telemetry()
        # Record telemetry to persistent store.
        record_telemetry(self._msg_count, self._char_count)
        # Optionally play TTS for the assistant reply.
        if role == "assistant":
            self._maybe_play_tts(content)
        # Auto‑scroll.
        self._scroll_to_bottom()

    def _handle_reply(self, reply: str):
        """Process the assistant reply received from the background thread.
        Updates telemetry, records response time, adds the message to the UI,
        appends to history, and re‑enables the Send button.
        """
        # Compute elapsed time since the request was dispatched.
        start = getattr(self, "_last_query_start", time.time())
        duration = time.time() - start
        self._response_times.append(duration)
        # UI updates – all run in the main Tkinter thread (this method is invoked via after).
        self._add_message("assistant", reply)
        self.history.append({"role": "assistant", "content": reply})
        self.send_btn.configure(state="normal")
        # If the reply is an error, log it.
        if reply.startswith("[Gemini Error:") or reply.startswith("[Error:"):
            print("AI error:", reply)
        # Update sidebar telemetry to reflect the new metrics.
        self._update_sidebar_telemetry()

    def submit_message(self, user_text: str, *, apply_template: bool = True):
        """Unified entry point for all user messages (Send, paste, voice, attach)."""
        user_text = user_text.strip()
        if not user_text:
            return

        system_instruction: Optional[str] = None
        if apply_template and self._pending_template:
            user_text = f"{self._pending_template}\n{user_text}"
            system_instruction = self._system_instruction
            if not self._template_sticky:
                self._pending_template = None
                self._pending_template_name = None
                self._system_instruction = None
                self._update_template_indicator()

        self._add_message("user", user_text)
        self.history.append({"role": "user", "content": user_text})
        self.send_btn.configure(state="disabled")
        self._last_query_start = time.time()
        history_snapshot = copy.deepcopy(self.history)
        sys_inst = system_instruction

        # Create the (initially empty) assistant bubble on the main thread;
        # the background worker streams text into its label as it arrives.
        row, reply_label = self._create_bubble("assistant", "…")

        def _worker():
            last_ui = 0.0

            def on_chunk(full_text: str):
                # Throttle UI updates to ~20 fps so fast streams don't flood
                # the Tk event queue; the final text is set in _finalize_reply.
                nonlocal last_ui
                now = time.time()
                if now - last_ui < 0.05:
                    return
                last_ui = now
                self.after(0, lambda: self._update_stream(reply_label, full_text))

            try:
                reply = self.ai_client.stream_chat_sync(
                    history_snapshot, on_chunk, system_instruction=sys_inst
                )
            except Exception as exc:
                reply = f"[Error: {exc}]"
                self._error_count += 1
            self.after(0, lambda: self._finalize_reply(reply, row, reply_label))

        threading.Thread(target=_worker, daemon=True).start()

    def _update_stream(self, label, text: str):
        """Live-update the streaming bubble and keep the view scrolled down."""
        try:
            label.configure(text=text)
            self._scroll_to_bottom()
        except Exception:
            pass  # bubble may already be destroyed

    def _finalize_reply(self, reply: str, row, label):
        """Finish a streamed reply: set final text, history, telemetry, TTS."""
        start = getattr(self, "_last_query_start", time.time())
        self._response_times.append(time.time() - start)
        try:
            label.configure(text=reply)
            row._search_text = reply
        except Exception:
            pass
        add_message({"role": "assistant", "content": reply})
        self.history.append({"role": "assistant", "content": reply})
        self._msg_count += 1
        self._char_count += len(reply)
        self.send_btn.configure(state="normal")
        if reply.startswith("[Gemini Error:") or reply.startswith("[Error:"):
            print("AI error:", reply)
        self._update_sidebar_telemetry()
        record_telemetry(self._msg_count, self._char_count)
        self._maybe_play_tts(reply)
        self._scroll_to_bottom()

    def _on_send(self):
        user_text = self.entry.get()
        self.entry.delete(0, ctk.END)
        self.submit_message(user_text)

    async def _fetch_reply(self):
        """Legacy async helper – delegates to submit_message for the last user turn."""
        import time
        start = time.time()
        try:
            reply = await self.ai_client.chat(self.history)
        except Exception as exc:
            reply = f"[Error: {exc}]"
            self._error_count += 1
        duration = time.time() - start
        self._response_times.append(duration)
        self._add_message("assistant", reply)
        self.history.append({"role": "assistant", "content": reply})
        self.send_btn.configure(state="normal")

    def export_conversation(self):
        """Export the current conversation history to a markdown file.
        The file is written under ``ai_assistant/data`` with a timestamped name.
        """
        import pathlib
        from datetime import datetime
        import ai_assistant.config as cfg
        folder = pathlib.Path(cfg.DATA_DIR)
        folder.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        out_path = folder / f"conversation_{timestamp}.md"
        with out_path.open("w", encoding="utf-8") as f:
            for msg in self.history:
                role = msg.get("role", "").capitalize()
                content = msg.get("content", "")
                f.write(f"**{role}:**\n> {content}\n\n")
        print(f"Conversation exported to {out_path}")

    def set_model(self, model_name: str):
        """Replace the underlying AI client with a different model.
        Called by the sidebar when the user selects a new model.
        """
        self.ai_client = AIClient(model=model_name)
