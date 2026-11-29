"""The click engine: runs the clicking on a background thread.

The window never blocks on it. It starts a run with ``start()``, asks it to
end with ``stop()``, and reads ``state``, ``clicks`` and friends to draw the
dial.
"""

import threading
import time

from pynput import mouse

BUTTONS = {
    "LEFT": mouse.Button.left,
    "MID": mouse.Button.middle,
    "RIGHT": mouse.Button.right,
}


class Run:
    """The options for one run, fixed at the moment it starts."""

    def __init__(self, button="LEFT", interval=0.05, delay=0.0, double=False,
                 fixed_spot=None, max_clicks=0, max_seconds=0.0,
                 corner_stop=False, avoid_window=False):
        self.button = BUTTONS[button]
        self.interval = float(interval)      # seconds between clicks
        self.delay = float(delay)            # countdown before the first click
        self.double = bool(double)           # double-click each time
        self.fixed_spot = tuple(fixed_spot) if fixed_spot else None
        self.max_clicks = int(max_clicks)    # 0 = no limit
        self.max_seconds = float(max_seconds)  # 0 = no limit
        self.corner_stop = bool(corner_stop)
        self.avoid_window = bool(avoid_window)


class Clicker:
    """Runs one clicking session at a time on a background thread."""

    def __init__(self):
        self._mouse = mouse.Controller()
        self._stop = threading.Event()
        self._thread = None
        self.clicks = 0
        self.state = "idle"       # idle | countdown | clicking | stopped | cancelled
        self.reason = "user"      # why the last run ended: user | clicks | time | corner | error
        self.go_time = 0.0        # when the countdown ends
        self.delay = 0.0
        self.interval = 0.05
        self.next_click = 0.0     # when the next click is due
        self.blocked = False      # True while holding fire over our own window
        # (x0, y0, x1, y1) of the app window, kept up to date by the window.
        self.avoid_rect = None

    @property
    def running(self):
        return self._thread is not None and self._thread.is_alive()

    def pointer(self):
        """Where the mouse pointer is now, as (x, y)."""
        return self._mouse.position

    def start(self, run):
        if self.running:
            return
        self._stop.clear()
        self.clicks = 0
        self.reason = "user"
        self.blocked = False
        self.delay = run.delay
        self.interval = run.interval
        self.go_time = time.perf_counter() + run.delay
        self.state = "countdown" if run.delay > 0 else "clicking"
        self._thread = threading.Thread(target=self._guarded, args=(run,), daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()

    # ---- the background thread -----------------------------------------
    def _guarded(self, run):
        try:
            self._run(run)
        except Exception:
            # Never leave the dial stuck on FIRING if clicking fails.
            self.reason = "error"
            self.state = "stopped"

    def _should_end(self, run, started):
        """A reason to end the run now, or None."""
        if run.max_seconds and time.perf_counter() - started >= run.max_seconds:
            return "time"
        if run.corner_stop:
            x, y = self._mouse.position
            # The very corner of the main screen. (Screens to the left of or
            # above it have negative positions, which must not count.)
            if 0 <= x <= 1 and 0 <= y <= 1:
                return "corner"
        return None

    def _pause(self, seconds, run, started):
        """Wait between clicks. Returns a reason if the run should end early.

        Uses time.sleep in short slices rather than Event.wait: on Windows,
        Event.wait rounds up to the system timer (about 15 ms), which would
        cap the rate near 64 clicks a second however high it was set.
        time.sleep has used a high-resolution timer there since Python 3.11.
        """
        end = time.perf_counter() + seconds
        check_at = 0.0
        while not self._stop.is_set():
            now = time.perf_counter()
            if now >= end:
                return None
            if now >= check_at:  # limits and the corner, about 20 times a second
                reason = self._should_end(run, started)
                if reason:
                    return reason
                check_at = now + 0.05
            time.sleep(min(end - now, 0.02))
        return None

    def _inside_own_window(self, point):
        rect = self.avoid_rect
        return bool(rect) and rect[0] <= point[0] <= rect[2] and rect[1] <= point[1] <= rect[3]

    def _run(self, run):
        # Countdown so the user can move the pointer to the target.
        started = time.perf_counter()
        countdown = Run(corner_stop=run.corner_stop)  # only the corner applies yet
        reason = self._pause(max(0.0, self.go_time - started), countdown, started)
        if self._stop.is_set() or reason:
            self.reason = reason or "user"
            self.state = "cancelled"
            return

        self.state = "clicking"
        started = time.perf_counter()
        next_time = started
        reason = None
        per_click = 2 if run.double else 1
        while not self._stop.is_set():
            reason = self._should_end(run, started)
            if reason:
                break
            pointer = self._mouse.position
            target = run.fixed_spot or pointer
            if run.avoid_window and self._inside_own_window(target):
                self.blocked = True       # hold fire; don't click our own controls
            else:
                self.blocked = False
                if run.fixed_spot:
                    # Jump to the spot, click, and hand the pointer back.
                    self._mouse.position = run.fixed_spot
                    self._mouse.click(run.button, per_click)
                    self._mouse.position = pointer
                else:
                    self._mouse.click(run.button, per_click)
                self.clicks += per_click
                if run.max_clicks and self.clicks >= run.max_clicks:
                    reason = "clicks"
                    break
            next_time += run.interval
            sleep_for = next_time - time.perf_counter()
            if sleep_for <= 0:
                # We fell behind; reset the schedule instead of bursting.
                next_time = time.perf_counter()
            self.next_click = next_time
            if sleep_for > 0:
                reason = self._pause(sleep_for, run, started)
                if reason:
                    break
        self.blocked = False
        self.reason = reason or "user"
        self.state = "stopped"
