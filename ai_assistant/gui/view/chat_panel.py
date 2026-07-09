"""ChatPanel UI component (view layer).

Displays the conversation between the user and the AI assistant and provides an input field with a Send button.
Messages appear in rounded bubbles that match the Apple‑inspired theme defined in `gui/themes.py`.
The panel uses the `AIClient` implemented in `ai/ai_client.py` to send the conversation history and stream the assistant's reply back into the UI.
"""

import asyncio
import customtkinter as ctk
import sys
from typing import List, Dict

# Import the AI client – a singleton per ChatPanel instance.
from ai_assistant.ai.ai_client import AIClient
from ai_assistant.ai.memory_manager import load_history, add_message


import pathlib
from ai_assistant.services.settings_service import SettingsService
from ai_assistant.database.database import Database
from ai_assistant.services.telemetry_service import record as record_telemetry

try:
    import pyttsx3
except Exception:
    pyttsx3 = None

class ChatPanel(ctk.CTkFrame):
    def __init__(self, master: ctk.CTk, **kwargs):
        super().__init__(master, corner_radius=12, **kwargs)
        self.history: List[Dict[str, str]] = load_history()
        self.ai_client = AIClient()
        # Telemetry counters
        import time
        self._msg_count = 0
        self._char_count = 0
        self._start_time = time.time()
        self._pending_template: str | None = None
        self._sidebar: object = None
        # Extended metrics
        self._response_times: List[float] = []
        self._error_count: int = 0
        # Load user preferences (e.g., TTS)
        self._load_user_preferences()
        self._tts_engine = None

        # Layout configuration – use pack for simplicity.
        self.message_frame = ctk.CTkScrollableFrame(self)
        self.message_frame.pack(fill="both", expand=True, padx=8, pady=8)

        # Input entry and Send button.
        self.entry = ctk.CTkEntry(self, placeholder_text="Type a message…")
        self.entry.pack(fill="x", side="left", expand=True, padx=8, pady=(0, 8))
        self.send_btn = ctk.CTkButton(self, text="Send", command=self._on_send)
        self.send_btn.pack(fill="x", side="right", padx=(0, 8), pady=(0, 8))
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

    def reset_telemetry(self):
        """Reset message/character counters and session timer."""
        import time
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
            import time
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
                txt = widget.cget("text").lower()
                if kw in txt:
                    widget.pack(fill="x", pady=4, padx=12)
                else:
                    widget.pack_forget()
            except Exception:
                continue

    def _add_message(self, role: str, content: str):
        """Add a bubble to the UI and update telemetry."""
        align = "e" if role == "user" else "w"
        # Use transparent background so the CustomTkinter theme colors apply.
        bubble = ctk.CTkLabel(
            self.message_frame,
            text=content,
            wraplength=600,
            corner_radius=12,
            fg_color="transparent",
            text_color=None,
        )
        bubble.pack(fill="x", pady=4, padx=12, anchor=align)
        if hasattr(self.message_frame, "_children"):
            self.message_frame._children.append(bubble)
        add_message({"role": role, "content": content})
        self._msg_count += 1
        self._char_count += len(content)
        self._update_sidebar_telemetry()
        # Record telemetry to persistent store.
        record_telemetry(self._msg_count, self._char_count)
        # Optionally play TTS for the assistant reply.
        self._maybe_play_tts(content)
        # Auto‑scroll.
        if hasattr(self.message_frame, "update_idletasks"):
            self.message_frame.update_idletasks()
        try:
            if hasattr(self.message_frame, "_canvas"):
                self.message_frame._canvas.yview_moveto(1.0)
            elif hasattr(self.message_frame, "canvas_view"):
                self.message_frame.canvas_view.scroll_to_bottom()
        except Exception:
            pass

    def _handle_reply(self, reply: str):
        """Process the assistant reply received from the background thread.
        Updates telemetry, records response time, adds the message to the UI,
        appends to history, and re‑enables the Send button.
        """
        import time
        # Compute elapsed time since the request was dispatched.
        start = getattr(self, "_last_query_start", time.time())
        duration = time.time() - start
        self._response_times.append(duration)
        # UI updates – all run in the main Tkinter thread (this method is invoked via after).
        self._add_message("assistant", reply)
        self.history.append({"role": "assistant", "content": reply})
        self.send_btn.configure(state="normal")
        # If the reply is an error, surface a desktop notification.
        if reply.startswith("[Gemini Error:"):
            try:
                from claude import tool  # type: ignore
                # Send a concise notification (no markdown).
                tool("PushNotification", {"message": reply, "status": "error"})
            except Exception:
                # Fallback: print to console if the tool import fails.
                print("Notification error:", reply)
        # Update sidebar telemetry to reflect the new metrics.
        self._update_sidebar_telemetry()

    def _on_send(self):
        user_text = self.entry.get().strip()
        if not user_text:
            return
        if self._pending_template:
            user_text = f"{self._pending_template}\n{user_text}"
            self._pending_template = None
        self.entry.delete(0, ctk.END)
        self._add_message("user", user_text)
        self.history.append({"role": "user", "content": user_text})
        self.send_btn.configure(state="disabled")
        # Record the start time for latency measurement.
        import time, threading, copy
        self._last_query_start = time.time()
        # Copy the conversation history to avoid race‑conditions while the request runs.
        history_snapshot = copy.deepcopy(self.history)
        def _worker():
            try:
                reply = asyncio.run(self.ai_client.chat(history_snapshot))
            except Exception as exc:
                reply = f"[Error: {exc}]"
                self._error_count += 1
            # Schedule UI updates on the main thread.
            self.after(0, lambda: self._handle_reply(reply))
        threading.Thread(target=_worker, daemon=True).start()


    async def _fetch_reply(self):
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
