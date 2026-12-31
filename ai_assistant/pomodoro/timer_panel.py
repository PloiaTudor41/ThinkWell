"""Pomodoro timer UI panel.

Provides a small panel with a time display and Start / Pause / Reset buttons.
It uses the PomodoroTimer service defined in timer_service.py.
"""
import customtkinter as ctk
import asyncio
from .timer_service import PomodoroTimer
from ai_assistant.gui.themes import (
    CORNER_RADIUS,
    DARK_PRIMARY,
    DARK_TEXT_MUTED,
    LIGHT_PRIMARY,
    LIGHT_TEXT_MUTED,
)

class PomodoroPanel(ctk.CTkFrame):
    def __init__(self, master, work_minutes=25, break_minutes=5, **kwargs):
        super().__init__(master, corner_radius=CORNER_RADIUS, **kwargs)
        self.work_seconds = work_minutes * 60
        self.break_seconds = break_minutes * 60
        self.timer = PomodoroTimer(
            work_duration=self.work_seconds,
            break_duration=self.break_seconds,
            on_tick=self._on_tick,
            on_phase_change=self._on_phase_change,
        )
        # -----------------------------------------------------------------
        # Interval settings (work / break minutes) – placed above the timer.
        # -----------------------------------------------------------------
        settings_frame = ctk.CTkFrame(self, fg_color="transparent", corner_radius=0)
        settings_frame.pack(fill="x", padx=8, pady=(2, 10))
        self._work_var = ctk.IntVar(value=work_minutes)
        self._break_var = ctk.IntVar(value=break_minutes)
        ctk.CTkLabel(settings_frame, text="Work", text_color=[LIGHT_TEXT_MUTED, DARK_TEXT_MUTED]).grid(row=0, column=0, padx=5, pady=2, sticky="e")
        # Use simple entry fields instead of CTkSpinbox (not available in this CTk version).
        work_entry = ctk.CTkEntry(
            settings_frame,
            width=60,
            textvariable=self._work_var,
        )
        work_entry.grid(row=0, column=1, padx=5, pady=2)
        ctk.CTkLabel(settings_frame, text="Break", text_color=[LIGHT_TEXT_MUTED, DARK_TEXT_MUTED]).grid(row=1, column=0, padx=5, pady=2, sticky="e")
        break_entry = ctk.CTkEntry(
            settings_frame,
            width=60,
            textvariable=self._break_var,
        )
        break_entry.grid(row=1, column=1, padx=5, pady=2)
        apply_btn = ctk.CTkButton(settings_frame, text="Apply", command=self._apply_intervals)
        apply_btn.grid(row=2, column=0, columnspan=2, pady=4)

        # UI – timer display and control buttons.
        self.time_label = ctk.CTkLabel(
            self,
            text=self._format_time(self.work_seconds),
            font=ctk.CTkFont(size=44, weight="bold"),
            text_color=[LIGHT_PRIMARY, DARK_PRIMARY],
        )
        self.time_label.pack(pady=(4, 12))
        # Buttons container
        btn_frame = ctk.CTkFrame(self, fg_color="transparent", corner_radius=0)
        btn_frame.pack(pady=5)
        self.start_btn = ctk.CTkButton(btn_frame, text="Start", width=74, command=self._start)
        self.start_btn.grid(row=0, column=0, padx=5)
        self.pause_btn = ctk.CTkButton(btn_frame, text="Pause", width=74, command=self._pause, state="disabled")
        self.pause_btn.grid(row=0, column=1, padx=5)
        self.reset_btn = ctk.CTkButton(btn_frame, text="Reset", width=74, command=self._reset, state="disabled")
        self.reset_btn.grid(row=0, column=2, padx=5)
        # Phase label
        self.phase_label = ctk.CTkLabel(
            self,
            text="Work",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=[LIGHT_TEXT_MUTED, DARK_TEXT_MUTED],
        )
        # Attach finish callback to trigger a notification when timer ends.
        self.timer.on_finish = self._timer_finished
        self.phase_label.pack(pady=5)

        # -----------------------------------------------------------------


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

    def _apply_intervals(self):
        """Apply the work/break minutes selected in the UI.
        Updates the underlying ``PomodoroTimer`` instance and refreshes the display
        if the timer is currently idle.
        """
        self.work_seconds = self._work_var.get() * 60
        self.break_seconds = self._break_var.get() * 60
        # Update the timer service durations.
        self.timer.work_duration = self.work_seconds
        self.timer.break_duration = self.break_seconds
        if not self.timer.is_running:
            self.time_label.configure(text=self._format_time(self.work_seconds))
            self.phase_label.configure(text="Work")

    def _timer_finished(self):
        """Callback invoked when the Pomodoro session ends.
        Currently prints a notice; the UI could replace this with a push notification.
        """
        print("✅ Pomodoro session complete!")
        # Future enhancement: integrate with PushNotification tool.
        # Example (outside this class):
        # from claude import tool
        # tool("PushNotification", {"message": "Pomodoro finished", "status": "info"})
