# nosec
# Placeholder tests for pomodoro timer service

import pytest
from ai_assistant.pomodoro.timer_service import PomodoroTimer

def test_timer_initial_state():
    timer = PomodoroTimer()
    # Default durations are expressed in seconds (25 min = 1500 sec, 5 min = 300 sec)
    assert timer.work_duration == 25 * 60  # nosec
    assert timer.break_duration == 5 * 60  # nosec

