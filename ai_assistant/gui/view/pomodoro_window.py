"""Pomodoro timer UI (view layer).

Provides a simple Pomodoro timer with configurable work/break durations, a running countdown display, and optional desktop notifications.
The UI can be opened from the Sidebar via the `open_pomodoro_window` helper.
"""

import customtkinter as ctk
import threading
import time
from datetime import datetime, timedelta

# Simple notification helper – on macOS uses `osascript`, on Windows uses `toast` via `win10toast` (optional).
def _notify(message: str):
    try:
        import platform
        if platform.system() == "Darwin":
            # Use AppleScript to show a notification.
            import subprocess
            subprocess.run([
                "osascript",
                "-e",
                f'display notification "{message}" with title "ThinkWell Pomodoro"',
            ])
        elif platform.system() == "Windows":
            try:
                from win10toast import ToastNotifier
                ToastNotifier().show_toast("ThinkWell Pomodoro", message, duration=5)
            except Exception:
                pass
    except Exception:
        pass

class PomodoroWindow(ctk.CTkToplevel):
    """Pomodoro timer window.
+
+    The original implementation lacked a helper function expected by the older
+    ``SideBar`` code.  The ``open_pomodoro_window`` function below provides a
+    simple factory that returns an instance of this class.
+    """
    """Pomodoro timer window.

    Parameters
    ----------
    master: ctk.CTk
        Parent window.
    work_minutes: int, default 25
        Length of work session.
    break_minutes: int, default 5
        Length of break session.
    """

    def __init__(self, master: ctk.CTk, work_minutes: int = 25, break_minutes: int = 5):
        super().__init__(master)
        self.title("Pomodoro Timer")
        self.geometry("300x350")
        self.work_duration = timedelta(minutes=work_minutes)
        self.break_duration = timedelta(minutes=break_minutes)
        self.is_running = False
        self.is_break = False
        self.remaining: timedelta = self.work_duration
        self._timer_thread = None

        # UI components
        self.label = ctk.CTkLabel(self, text=self._format_time(self.remaining), font=("Helvetica", 24))
        self.label.pack(pady=20)

        # -----------------------------------------------------------------
        # Control panel – start / pause / reset
        # -----------------------------------------------------------------
        self.start_btn = ctk.CTkButton(self, text="Start", command=self.start)
        self.start_btn.pack(side="left", padx=10, pady=10)

        self.pause_btn = ctk.CTkButton(self, text="Pause", command=self.pause, state="disabled")
        self.pause_btn.pack(side="left", padx=10, pady=10)

        self.reset_btn = ctk.CTkButton(self, text="Reset", command=self.reset, state="disabled")
        self.reset_btn.pack(side="left", padx=10, pady=10)

        # -----------------------------------------------------------------
        # Interval settings – allow user to change work / break lengths.
        # -----------------------------------------------------------------
        settings_frame = ctk.CTkFrame(self)
        settings_frame.pack(fill="x", padx=10, pady=5)

        self._work_var = ctk.IntVar(value=work_minutes)
        self._break_var = ctk.IntVar(value=break_minutes)

        ctk.CTkLabel(settings_frame, text="Work (min):").grid(row=0, column=0, padx=5, pady=2, sticky="e")
        work_spin = ctk.CTkSpinbox(
            settings_frame,
            from_=1,
            to=120,
            increment=1,
            textvariable=self._work_var,
            width=60,
        )
        work_spin.grid(row=0, column=1, padx=5, pady=2)

        ctk.CTkLabel(settings_frame, text="Break (min):").grid(row=1, column=0, padx=5, pady=2, sticky="e")
        break_spin = ctk.CTkSpinbox(
            settings_frame,
            from_=1,
            to=60,
            increment=1,
            textvariable=self._break_var,
            width=60,
        )
        break_spin.grid(row=1, column=1, padx=5, pady=2)

        apply_btn = ctk.CTkButton(settings_frame, text="Apply", command=self._apply_intervals)
        apply_btn.grid(row=2, column=0, columnspan=2, pady=4)

    def _format_time(self, delta: timedelta) -> str:
        total_seconds = int(delta.total_seconds())
        minutes, seconds = divmod(total_seconds, 60)
        return f"{minutes:02d}:{seconds:02d}"

    def _tick(self):
        while self.is_running and self.remaining.total_seconds() > 0:
            time.sleep(1)
            self.remaining -= timedelta(seconds=1)
            self.label.configure(text=self._format_time(self.remaining))
        if self.is_running:
            # Session finished – toggle between work/break.
            self.is_break = not self.is_break
            self.remaining = self.break_duration if self.is_break else self.work_duration
            session = "Break" if self.is_break else "Work"
            _notify(f"{session} session started!")
            # Continue automatically.
            self._tick()

    def start(self):
        """Start the pomodoro timer.
        Enables the pause and reset buttons, disables start to prevent double starts,
        and launches the background ticking thread.
        """
        if not self.is_running:
            self.is_running = True
            self.start_btn.configure(state="disabled")
            self.pause_btn.configure(state="normal")
            self.reset_btn.configure(state="normal")
            self._timer_thread = threading.Thread(target=self._tick, daemon=True)
            self._timer_thread.start()

    def pause(self):
        """Pause the timer, allowing it to be resumed later."""
        if self.is_running:
            self.is_running = False
            self.start_btn.configure(state="normal")
            self.pause_btn.configure(state="disabled")

    def reset(self):
        """Reset the timer to the initial work duration and clear state."""
        self.is_running = False
        self.is_break = False
        self.remaining = self.work_duration
        self.label.configure(text=self._format_time(self.remaining))
        self.start_btn.configure(state="normal")
        self.pause_btn.configure(state="disabled")
        self.reset_btn.configure(state="disabled")

    def _apply_intervals(self):
        """Apply the user‑selected work/break minutes.
        If the timer is currently idle, also reset the displayed time so the
        new settings take effect immediately. If a session is running, the
        change will be applied after the current session finishes.
        """
        # Update the underlying timedeltas.
        self.work_duration = timedelta(minutes=self._work_var.get())
        self.break_duration = timedelta(minutes=self._break_var.get())
        # If the timer is not running, reflect the new work duration right away.
        if not self.is_running:
            self.remaining = self.work_duration
            self.label.configure(text=self._format_time(self.remaining))
        # No need to alter button states – they stay as‑is.


def open_pomodoro_window(master: ctk.CTk, work_minutes: int = 25, break_minutes: int = 5) -> PomodoroWindow:
    """Factory function for compatibility.
+
+    Parameters
+    ----------
+    master: ctk.CTk
+        Parent window.
+    work_minutes: int, optional
+        Length of a work session (default 25).
+    break_minutes: int, optional
+        Length of a break session (default 5).
+    """
    return PomodoroWindow(master, work_minutes=work_minutes, break_minutes=break_minutes)

