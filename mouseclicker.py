"""Mouse Clicker - rapidly clicks the mouse until you press the space bar.

Controls
--------
* Start button (or F6 from anywhere): starts clicking after a short countdown,
  so you have time to move the pointer to where you want to click.
* SPACE (from anywhere): stops clicking immediately.
* ESC (from anywhere): also stops clicking (backup stop key).

Clicks happen wherever the mouse pointer currently is.
"""

import threading
import time
import tkinter as tk
from tkinter import ttk

from pynput import keyboard, mouse

START_HOTKEY = keyboard.Key.f6
STOP_KEYS = {keyboard.Key.space, keyboard.Key.esc}

BUTTONS = {
    "Left": mouse.Button.left,
    "Right": mouse.Button.right,
    "Middle": mouse.Button.middle,
}


class Clicker:
    """Runs the click loop on a background thread."""

    def __init__(self):
        self._mouse = mouse.Controller()
        self._stop = threading.Event()
        self._thread = None
        self.clicks = 0

    @property
    def running(self):
        return self._thread is not None and self._thread.is_alive()

    def start(self, button, clicks_per_second, delay_seconds, on_status):
        if self.running:
            return
        self._stop.clear()
        self.clicks = 0
        self._thread = threading.Thread(
            target=self._run,
            args=(button, clicks_per_second, delay_seconds, on_status),
            daemon=True,
        )
        self._thread.start()

    def stop(self):
        self._stop.set()

    def _run(self, button, clicks_per_second, delay_seconds, on_status):
        # Countdown so the user can move the pointer to the target.
        remaining = delay_seconds
        while remaining > 0:
            on_status(f"Starting in {remaining:.0f}s... (SPACE to cancel)")
            if self._stop.wait(1):
                on_status("Cancelled.")
                return
            remaining -= 1

        on_status("CLICKING - press SPACE to stop")
        interval = 1.0 / clicks_per_second
        next_time = time.perf_counter()
        while not self._stop.is_set():
            self._mouse.click(button)
            self.clicks += 1
            next_time += interval
            sleep_for = next_time - time.perf_counter()
            if sleep_for > 0:
                self._stop.wait(sleep_for)
            else:
                # We fell behind; reset the schedule instead of bursting.
                next_time = time.perf_counter()
        on_status(f"Stopped. {self.clicks} clicks.")


class App:
    def __init__(self, root):
        self.root = root
        self.clicker = Clicker()

        root.title("Mouse Clicker")
        root.resizable(False, False)
        root.attributes("-topmost", True)

        frame = ttk.Frame(root, padding=14)
        frame.grid()

        ttk.Label(frame, text="Clicks per second:").grid(row=0, column=0, sticky="w")
        self.cps = tk.IntVar(value=20)
        ttk.Spinbox(frame, from_=1, to=200, textvariable=self.cps, width=8).grid(
            row=0, column=1, sticky="w", pady=3
        )

        ttk.Label(frame, text="Mouse button:").grid(row=1, column=0, sticky="w")
        self.button = tk.StringVar(value="Left")
        ttk.Combobox(
            frame, textvariable=self.button, values=list(BUTTONS),
            state="readonly", width=8,
        ).grid(row=1, column=1, sticky="w", pady=3)

        ttk.Label(frame, text="Start delay (sec):").grid(row=2, column=0, sticky="w")
        self.delay = tk.IntVar(value=3)
        ttk.Spinbox(frame, from_=0, to=30, textvariable=self.delay, width=8).grid(
            row=2, column=1, sticky="w", pady=3
        )

        buttons = ttk.Frame(frame)
        buttons.grid(row=3, column=0, columnspan=2, pady=(10, 4))
        ttk.Button(buttons, text="Start (F6)", command=self.start).grid(row=0, column=0, padx=4)
        ttk.Button(buttons, text="Stop (Space)", command=self.stop).grid(row=0, column=1, padx=4)

        self.status = tk.StringVar(value="Ready. Press Start or F6.")
        ttk.Label(frame, textvariable=self.status, foreground="#0a5").grid(
            row=4, column=0, columnspan=2, pady=(6, 0)
        )
        ttk.Label(
            frame,
            text="Clicks happen wherever your mouse pointer is.\n"
                 "Press SPACE (or ESC) anywhere to stop.",
            foreground="#666", justify="center",
        ).grid(row=5, column=0, columnspan=2, pady=(6, 0))

        # Global keyboard listener: works even when this window isn't focused.
        self.listener = keyboard.Listener(on_press=self._on_key)
        self.listener.daemon = True
        self.listener.start()

        root.protocol("WM_DELETE_WINDOW", self.quit)

    def _set_status(self, text):
        # Called from worker threads; marshal onto the Tk thread.
        self.root.after(0, self.status.set, text)

    def _on_key(self, key):
        if key in STOP_KEYS:
            self.clicker.stop()
        elif key == START_HOTKEY:
            self.root.after(0, self.start)

    def start(self):
        if self.clicker.running:
            return
        try:
            cps = max(1, min(200, int(self.cps.get())))
            delay = max(0, min(30, int(self.delay.get())))
        except (tk.TclError, ValueError):
            self.status.set("Please enter valid numbers.")
            return
        self.clicker.start(BUTTONS[self.button.get()], cps, delay, self._set_status)

    def stop(self):
        self.clicker.stop()

    def quit(self):
        self.clicker.stop()
        self.listener.stop()
        self.root.destroy()


def main():
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
