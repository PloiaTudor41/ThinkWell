"""Pomodoro timer UI panel.

Provides a small panel with a time display and Start / Pause / Reset buttons.
It uses the PomodoroTimer service defined in timer_service.py.
"""
import customtkinter as ctk
import asyncio
from .timer_service import PomodoroTimer

class PomodoroPanel(ctk.CTkFrame):
    def __init__(self, master, work_minutes=25, break_minutes=5, **kwargs):
        super().__init__(master, corner_radius=12, **kwargs)
        self.work_seconds = work_minutes * 60
        self.break_seconds = break_minutes * 60
        self.timer = PomodoroTimer(
            work_duration=self.work_seconds,
            break_duration=self.break_seconds,
            on_tick=self._on_tick,
            on_phase_change=self._on_phase_change,
        )
        # UI
        self.time_label = ctk.CTkLabel(self, text=self._format_time(self.work_seconds), font=("Helvetica", 24))
        self.time_label.pack(pady=10)
        # Buttons container
        btn_frame = ctk.CTkFrame(self)
        btn_frame.pack(pady=5)
        self.start_btn = ctk.CTkButton(btn_frame, text="Start", command=self._start)
        self.start_btn.grid(row=0, column=0, padx=5)
        self.pause_btn = ctk.CTkButton(btn_frame, text="Pause", command=self._pause, state="disabled")
        self.pause_btn.grid(row=0, column=1, padx=5)
        self.reset_btn = ctk.CTkButton(btn_frame, text="Reset", command=self._reset, state="disabled")
        self.reset_btn.grid(row=0, column=2, padx=5)
        # Phase label
        self.phase_label = ctk.CTkLabel(self, text="Work", font=("Helvetica", 12))
        self.phase_label.pack(pady=5)

    def _format_time(self, secs: int) -> str:
        mins, sec = divmod(secs, 60)
        return f"{mins:02d}:{sec:02d}"

    def _on_tick(self, seconds_left: int):
        # UI updates must run in the event loop thread
        self.time_label.configure(text=self._format_time(seconds_left))

    def _on_phase_change(self, phase: str):
        self.phase_label.configure(text="Break" if phase == "break" else "Work")
        # reset display for new phase
        total = self.break_seconds if phase == "break" else self.work_seconds
        self.time_label.configure(text=self._format_time(total))

    def _start(self):
        self.timer.start()
        self.start_btn.configure(state="disabled")
        self.pause_btn.configure(state="normal")
        self.reset_btn.configure(state="normal")

    def _pause(self):
        self.timer.pause()
        self.pause_btn.configure(text="Resume", command=self._resume)

    def _resume(self):
        self.timer.resume()
        self.pause_btn.configure(text="Pause", command=self._pause)

    def _reset(self):
        self.timer.reset()
        self.start_btn.configure(state="normal")
        self.pause_btn.configure(state="disabled", text="Pause", command=self._pause)
        self.reset_btn.configure(state="disabled")
        # reset display to initial work time
        self.time_label.configure(text=self._format_time(self.work_seconds))
        self.phase_label.configure(text="Work")
