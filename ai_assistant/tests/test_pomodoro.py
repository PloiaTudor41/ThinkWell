# nosec
"""Pomodoro timer tests.

We verify that the ``on_finish`` callback is invoked when the timer completes.
The timer runs asynchronously; the test uses ``asyncio`` to drive it.
"""

import asyncio
import pytest
from ai_assistant.pomodoro.timer_service import PomodoroTimer

@pytest.mark.asyncio
async def test_pomodoro_finish_callback(monkeypatch):
    called = False
    def on_finish():
        nonlocal called
        called = True
    # Use very short durations for the test (1 second each).
    timer = PomodoroTimer(work_duration=1, break_duration=1, on_finish=on_finish)
    timer.start()
    # Give the timer enough time to run through both phases (≈2 seconds).
    await asyncio.sleep(2.5)
    assert called, "on_finish callback should have been called after timer ends"
