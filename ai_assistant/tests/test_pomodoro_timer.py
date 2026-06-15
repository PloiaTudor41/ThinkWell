# Placeholder tests for pomodoro timer service

import pytest
from ai_assistant.pomodoro.timer_service import PomodoroTimer

def test_timer_initial_state():
    timer = PomodoroTimer()
    assert timer.work_minutes == 25  # default value
    assert timer.break_minutes == 5
