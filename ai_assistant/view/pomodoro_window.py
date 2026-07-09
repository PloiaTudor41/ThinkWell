"""Legacy wrapper for backward compatibility.

Exports ``PomodoroWindow`` and provides ``open_pomodoro_window`` helper expected by the sidebar.
"""

from ai_assistant.gui.view.pomodoro_window import PomodoroWindow

def open_pomodoro_window(master, work_minutes: int = 25, break_minutes: int = 5) -> PomodoroWindow:
    """Create and return a PomodoroWindow instance.

    Parameters
    ----------
    master: ctk.CTk
        Parent window.
    work_minutes: int, default 25
        Work session length.
    break_minutes: int, default 5
        Break session length.
    """
    return PomodoroWindow(master, work_minutes=work_minutes, break_minutes=break_minutes)
