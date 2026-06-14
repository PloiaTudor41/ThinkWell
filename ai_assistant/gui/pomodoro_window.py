"""Helper that opens the Pomodoro timer in a separate window.

Usage: from .pomodoro_window import open_pomodoro_window
"""
import customtkinter as ctk
from ..pomodoro.timer_panel import PomodoroPanel

def open_pomodoro_window(master):
    """Create a CTkToplevel containing a PomodoroPanel.
    """
    win = ctk.CTkToplevel(master)
    win.title("Pomodoro Timer")
    win.geometry("300x250")
    PomodoroPanel(win).pack(fill="both", expand=True, padx=10, pady=10)
    # Keep a reference so it isn’t garbage‑collected
    win.focus_set()
    return win
