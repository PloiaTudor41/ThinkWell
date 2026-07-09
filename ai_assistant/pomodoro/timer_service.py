import asyncio
import logging
from datetime import timedelta

logger = logging.getLogger(__name__)

class PomodoroTimer:
    """Simple async pomodoro timer.
    * work_duration and break_duration are in seconds.
    * start() begins the work period, then automatically switches to break.
    * pause() stops the countdown, resume() continues.
    * reset() stops and clears state.
    * on_tick callback receives remaining seconds each second.
    * on_phase_change receives the string "work" or "break".
    """

    def __init__(self, work_duration: int = 25 * 60, break_duration: int = 5 * 60,
                 on_tick=None, on_phase_change=None, on_finish=None):
        self.work_duration = work_duration
        self.break_duration = break_duration
        self.on_tick = on_tick
        self.on_phase_change = on_phase_change
        self.on_finish = on_finish
        self._running = False
        self._paused = False
        self._task: asyncio.Task | None = None
        self._seconds_left = 0
        self._phase = "work"  # or "break"

    async def _run(self):
        self._seconds_left = self.work_duration
        self._phase = "work"
        if self.on_phase_change:
            self.on_phase_change(self._phase)
        while self._running and self._seconds_left > 0:
            if self._paused:
                await asyncio.sleep(0.1)
                continue
            await asyncio.sleep(1)
            self._seconds_left -= 1
            if self.on_tick:
                self.on_tick(self._seconds_left)
        if not self._running:
            return
        # switch phase
        self._phase = "break" if self._phase == "work" else "work"
        self._seconds_left = self.break_duration if self._phase == "break" else self.work_duration
        if self.on_phase_change:
            self.on_phase_change(self._phase)
        # continue counting down the new phase
        while self._running and self._seconds_left > 0:
            if self._paused:
                await asyncio.sleep(0.1)
                continue
            await asyncio.sleep(1)
            self._seconds_left -= 1
            if self.on_tick:
                self.on_tick(self._seconds_left)
        # timer finished – stop automatically
        self._running = False
        if self.on_finish:
            try:
                self.on_finish()
            except Exception as exc:  # pragma: no cover
                logger.error(f"Pomodoro finish callback failed: {exc}")
        logger.info("Pomodoro timer finished")

    def start(self):
        """Start the asynchronous pomodoro timer.
        This method ensures an event loop is running in a background thread,
        avoiding the "no running event loop" RuntimeError when called from a
        synchronous GUI context.
        """
        if self._running:
            return
        self._running = True
        self._paused = False
        # Run the async _run coroutine in its own event loop thread.
        import threading
        def _run_loop():
            # Each thread gets its own event loop.
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            self._task = loop.create_task(self._run())
            try:
                loop.run_until_complete(self._task)
            finally:
                loop.close()
        self._timer_thread = threading.Thread(target=_run_loop, daemon=True)
        self._timer_thread.start()
        logger.info("Pomodoro timer started in background thread")

    def pause(self):
        self._paused = True
        logger.info("Pomodoro timer paused")

    def resume(self):
        if not self._running:
            self.start()
        self._paused = False
        logger.info("Pomodoro timer resumed")

    def reset(self):
        self._running = False
        self._paused = False
        if self._task:
            self._task.cancel()
        self._seconds_left = 0
        logger.info("Pomodoro timer reset")

    @property
    def seconds_left(self) -> int:
        return self._seconds_left

    @property
    def phase(self) -> str:
        return self._phase
