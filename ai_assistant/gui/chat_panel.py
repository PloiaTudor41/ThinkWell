"""ChatPanel UI component.

Displays the conversation between the user and the AI assistant and provides an input field with a Send button.
Messages appear in rounded bubbles that match the Apple-inspired theme defined in `gui/themes.py`.

The panel uses the `AIClient` implemented in `ai/ai_client.py` to send the
conversation history and streams the assistant's reply back into the UI.
"""

import asyncio
import customtkinter as ctk
from typing import List, Dict

# Import the AI client – a singleton per ChatPanel instance.
from ..ai.ai_client import AIClient
from ..ai.memory_manager import load_history, add_message


class ChatPanel(ctk.CTkFrame):
    """Widget containing the scrolling chat view and the entry area.

    Maintains an internal `self.history` list of messages in the OpenAI/Claude
    schema: ``[{"role": "user", "content": "..."}, ...]``.
    """

    def __init__(self, master: ctk.CTk, **kwargs):
        super().__init__(master, corner_radius=12, **kwargs)
        self.history: List[Dict[str, str]] = load_history()
        self.ai_client = AIClient()

        # Layout configuration.
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Scrollable container for message bubbles.
        self.message_frame = ctk.CTkScrollableFrame(self)
        self.message_frame.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)

        # Input entry and Send button.
        self.entry = ctk.CTkEntry(self, placeholder_text="Type a message…")
        self.entry.grid(row=1, column=0, sticky="ew", padx=8, pady=(0, 8))
        self.send_btn = ctk.CTkButton(self, text="Send", command=self._on_send)
        self.send_btn.grid(row=1, column=1, sticky="e", padx=(0, 8), pady=(0, 8))
        self.entry.bind("<Return>", lambda e: self._on_send())

    def _add_message(self, role: str, content: str):
        """Add a bubble to the UI.

        role is either "user" or "assistant" – determines alignment and colour.
        """
        bg = "#D1E8FF" if role == "user" else "#E0E0E0"
        align = "e" if role == "user" else "w"
        bubble = ctk.CTkLabel(
            self.message_frame,
            text=content,
            wraplength=600,
            corner_radius=12,
            fg_color=bg,
            text_color="#000000",
        )
        bubble.pack(fill="x", pady=4, padx=12, anchor=align)
        add_message({"role": role, "content": content})
        # Auto‑scroll.
        self.message_frame.update_idletasks()
        # Auto‑scroll: attempt to move the internal canvas to bottom if it exists
        try:
            self.message_frame._canvas.yview_moveto(1.0)
        except Exception:
            # Fallback – many CustomTkinter versions expose the canvas differently
            try:
                self.message_frame.canvas_view.scroll_to_bottom()
            except Exception as e:
                # Log the error but continue – auto‑scroll is non‑critical
                print(f"Auto‑scroll error: {e}")

    def _on_send(self):
        user_text = self.entry.get().strip()
        if not user_text:
            return
        self.entry.delete(0, ctk.END)
        self._add_message("user", user_text)
        self.history.append({"role": "user", "content": user_text})
        self.send_btn.configure(state="disabled")
        # Ensure an asyncio event loop exists before scheduling the async fetch
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        loop.create_task(self._fetch_reply())

    async def _fetch_reply(self):
        try:
            reply = await self.ai_client.chat(self.history)
        except Exception as exc:
            reply = f"[Error: {exc}]"
        self._add_message("assistant", reply)
        self.history.append({"role": "assistant", "content": reply})
        self.send_btn.configure(state="normal")

    def set_model(self, model_name: str):
        """Replace the underlying AI client with a different model.
        Called by the sidebar when the user selects a new model.
        """
        self.ai_client = AIClient(model=model_name)
