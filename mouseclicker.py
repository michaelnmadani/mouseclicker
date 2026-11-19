"""Mouse Clicker - rapidly clicks the mouse until you press the space bar.

Controls
--------
* ENGAGE button (or F6 from anywhere): starts clicking after a short countdown,
  so you have time to move the pointer to where you want to click.
* SPACE (from anywhere): stops clicking immediately.
* ESC (from anywhere): also stops clicking (backup stop key).

Clicks happen wherever the mouse pointer currently is.
"""

import math
import sys
import threading
import time
import tkinter as tk
import tkinter.font as tkfont

from pynput import keyboard, mouse

START_HOTKEY = keyboard.Key.f6
STOP_KEYS = {keyboard.Key.space, keyboard.Key.esc}

BUTTONS = {
    "LEFT": mouse.Button.left,
    "MID": mouse.Button.middle,
    "RIGHT": mouse.Button.right,
}

# ---------------------------------------------------------------- palette ---
BG = "#070b14"
PANEL = "#0c1322"
GRID = "#13213a"
DIM = "#1d3550"
TEXT = "#cfe8ff"
MUTED = "#5f7a99"
CYAN = "#00e5ff"
AMBER = "#ffb000"
MAGENTA = "#ff2e88"
LIME = "#3dff9a"


def mix(c1, c2, t):
    """Blend two #rrggbb colours; t=0 -> c1, t=1 -> c2."""
    t = max(0.0, min(1.0, t))
    a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def pick_font(*names):
    available = set(tkfont.families())
    for name in names:
        if name in available:
            return name
    return "TkDefaultFont"


# ---------------------------------------------------------------- engine ----
class Clicker:
    """Runs the click loop on a background thread. The UI polls its state."""

    def __init__(self):
        self._mouse = mouse.Controller()
        self._stop = threading.Event()
        self._thread = None
        self.clicks = 0
        self.state = "idle"  # idle | countdown | clicking | stopped | cancelled
        self.go_time = 0.0
        self.delay = 0.0

    @property
    def running(self):
        return self._thread is not None and self._thread.is_alive()

    def start(self, button, clicks_per_second, delay_seconds):
        if self.running:
            return
        self._stop.clear()
        self.clicks = 0
        self.delay = float(delay_seconds)
        self.go_time = time.perf_counter() + self.delay
        self.state = "countdown" if delay_seconds > 0 else "clicking"
        self._thread = threading.Thread(
            target=self._run, args=(button, clicks_per_second), daemon=True
        )
        self._thread.start()

    def stop(self):
        self._stop.set()

    def _run(self, button, clicks_per_second):
        # Countdown so the user can move the pointer to the target.
        if self._stop.wait(max(0.0, self.go_time - time.perf_counter())):
            self.state = "cancelled"
            return

        self.state = "clicking"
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
        self.state = "stopped"


# ---------------------------------------------------------------- widgets ---
class NeonButton(tk.Canvas):
    """Flat button with chamfered corners and a glowing outline."""

    def __init__(self, master, text, sub, color, command, width=180, height=58, font=None):
        super().__init__(master, width=width, height=height, bg=PANEL,
                         highlightthickness=0, cursor="hand2")
        self.text, self.sub, self.color, self.command = text, sub, color, command
        self.w, self.h, self.font = width, height, font
        self.hover = False
        self.bind("<Enter>", lambda e: self._set_hover(True))
        self.bind("<Leave>", lambda e: self._set_hover(False))
        self.bind("<ButtonRelease-1>", lambda e: self.command())
        self.draw()

    def _set_hover(self, value):
        self.hover = value
        self.draw()

    def draw(self):
        self.delete("all")
        w, h, k = self.w - 2, self.h - 2, 12
        pts = [1 + k, 1, w, 1, w, h - k, w - k, h, 1, h, 1, 1 + k]
        fill = mix(PANEL, self.color, 0.28 if self.hover else 0.10)
        self.create_polygon(pts, fill=fill, outline=self.color, width=2)
        # Corner accents.
        self.create_line(w - 18, h - 4, w - 4, h - 18, fill=self.color, width=2)
        self.create_text(self.w / 2, self.h / 2 - 7, text=self.text,
                         fill=TEXT if self.hover else self.color,
                         font=(self.font, 14, "bold"))
        self.create_text(self.w / 2, self.h / 2 + 13, text=self.sub,
                         fill=mix(self.color, BG, 0.35), font=(self.font, 8))


class Stepper(tk.Frame):
    """Label + [ - ] value [ + ] control with press-and-hold repeat."""

    def __init__(self, master, label, value, lo, hi, unit, fonts):
        super().__init__(master, bg=PANEL)
        self.value, self.lo, self.hi, self.unit = value, lo, hi, unit
        self._repeat_job = None
        ui, mono = fonts

        tk.Label(self, text=label, bg=PANEL, fg=MUTED, font=(ui, 9, "bold"),
                 anchor="w", width=16).grid(row=0, column=0, sticky="w")
        self.minus = self._arrow("−", -1, ui)
        self.minus.grid(row=0, column=1)

        # Typeable field: [ 20  CPS ] inside one glowing box.
        self.box = tk.Frame(self, bg=BG, highlightthickness=1,
                            highlightbackground=DIM, highlightcolor=CYAN)
        self.box.grid(row=0, column=2, padx=4)
        self.text = tk.StringVar()
        digits = len(str(hi))
        vcmd = (self.register(lambda s: s == "" or (s.isdigit() and len(s) <= digits)), "%P")
        self.entry = tk.Entry(self.box, textvariable=self.text, width=4,
                              justify="right", bg=BG, fg=CYAN, insertbackground=CYAN,
                              selectbackground=mix(BG, CYAN, 0.4), selectforeground=TEXT,
                              relief="flat", bd=0, highlightthickness=0,
                              font=(mono, 13, "bold"), validate="key", validatecommand=vcmd)
        self.entry.pack(side="left", padx=(6, 2), ipady=2)
        tk.Label(self.box, text=unit, bg=BG, fg=MUTED, width=3, anchor="w",
                 font=(mono, 9, "bold")).pack(side="left", padx=(0, 6))

        self.plus = self._arrow("+", +1, ui)
        self.plus.grid(row=0, column=3)

        self.entry.bind("<Return>", lambda e: (self.commit(), self.winfo_toplevel().focus_set()))
        self.entry.bind("<KP_Enter>", lambda e: (self.commit(), self.winfo_toplevel().focus_set()))
        self.entry.bind("<FocusOut>", lambda e: self.commit())
        self.entry.bind("<FocusIn>", lambda e: self.entry.select_range(0, "end"))
        self.entry.bind("<Up>", lambda e: self.step(1))
        self.entry.bind("<Down>", lambda e: self.step(-1))
        for w in (self.entry, self.box):
            w.bind("<MouseWheel>", lambda e: self.step(1 if e.delta > 0 else -1))
            w.bind("<Button-4>", lambda e: self.step(1))
            w.bind("<Button-5>", lambda e: self.step(-1))
        self.render()

    def _arrow(self, text, direction, ui):
        b = tk.Label(self, text=text, bg=PANEL, fg=CYAN, font=(ui, 13, "bold"),
                     width=2, cursor="hand2", highlightthickness=1,
                     highlightbackground=DIM)
        b.bind("<ButtonPress-1>", lambda e: self._press(direction))
        b.bind("<ButtonRelease-1>", lambda e: self._release())
        b.bind("<Enter>", lambda e: b.config(bg=mix(PANEL, CYAN, 0.18)))
        b.bind("<Leave>", lambda e: (b.config(bg=PANEL), self._release()))
        return b

    def _press(self, direction, delay=400):
        self.step(direction)
        self._repeat_job = self.after(delay, self._press, direction, 60)

    def _release(self):
        if self._repeat_job:
            self.after_cancel(self._repeat_job)
            self._repeat_job = None

    def commit(self):
        """Apply whatever was typed, clamped to the allowed range."""
        typed = self.text.get().strip()
        if typed.isdigit():
            self.value = max(self.lo, min(self.hi, int(typed)))
        self.render()
        return self.value

    def step(self, direction):
        self.commit()
        self.value = max(self.lo, min(self.hi, self.value + direction))
        self.render()

    def render(self):
        self.text.set(str(self.value))


class Segmented(tk.Frame):
    """Row of mutually exclusive toggle buttons."""

    def __init__(self, master, label, options, value, fonts):
        super().__init__(master, bg=PANEL)
        ui, mono = fonts
        self.value = value
        self.cells = {}
        tk.Label(self, text=label, bg=PANEL, fg=MUTED, font=(ui, 9, "bold"),
                 anchor="w", width=16).grid(row=0, column=0, sticky="w")
        row = tk.Frame(self, bg=PANEL)
        row.grid(row=0, column=1)
        for i, opt in enumerate(options):
            cell = tk.Label(row, text=opt, font=(mono, 9, "bold"), width=6,
                            cursor="hand2", highlightthickness=1, pady=3)
            cell.grid(row=0, column=i, padx=(0 if i == 0 else 3, 0))
            cell.bind("<Button-1>", lambda e, o=opt: self.select(o))
            self.cells[opt] = cell
        self.select(value)

    def select(self, opt):
        self.value = opt
        for name, cell in self.cells.items():
            on = name == opt
            cell.config(bg=mix(PANEL, CYAN, 0.25) if on else BG,
                        fg=TEXT if on else MUTED,
                        highlightbackground=CYAN if on else DIM)


# ---------------------------------------------------------------- app -------
class App:
    SIZE = 250  # reactor diameter area

    def __init__(self, root):
        self.root = root
        self.clicker = Clicker()
        self.frame_no = 0
        self.rate_samples = []
        self.last_total = 0

        self.ui = pick_font("Bahnschrift", "Segoe UI", "Helvetica Neue", "DejaVu Sans")
        self.mono = pick_font("Cascadia Mono", "Consolas", "Menlo", "DejaVu Sans Mono")
        fonts = (self.ui, self.mono)

        root.title("Mouse Clicker")
        root.configure(bg=BG)
        root.resizable(False, False)
        root.attributes("-topmost", True)
        _dark_title_bar(root)

        outer = tk.Frame(root, bg=BG, padx=14, pady=12)
        outer.pack()

        # Header ---------------------------------------------------------
        head = tk.Frame(outer, bg=BG)
        head.pack(fill="x")
        tk.Label(head, text="◢ AUTOCLICK", bg=BG, fg=CYAN,
                 font=(self.ui, 16, "bold")).pack(side="left")
        tk.Label(head, text="// CORE", bg=BG, fg=MUTED,
                 font=(self.ui, 16)).pack(side="left", padx=(6, 0))
        self.online = tk.Label(head, text="● ONLINE", bg=BG, fg=LIME,
                               font=(self.mono, 9, "bold"))
        self.online.pack(side="right")
        tk.Frame(outer, bg=DIM, height=1).pack(fill="x", pady=(6, 10))

        # Reactor display ------------------------------------------------
        self.reactor = tk.Canvas(outer, width=self.SIZE, height=self.SIZE,
                                 bg=BG, highlightthickness=0)
        self.reactor.pack()

        # Status line ----------------------------------------------------
        self.status = tk.Label(outer, bg=BG, fg=CYAN, font=(self.mono, 10, "bold"))
        self.status.pack(pady=(6, 10))

        # Settings panel -------------------------------------------------
        panel = tk.Frame(outer, bg=PANEL, padx=14, pady=12,
                         highlightthickness=1, highlightbackground=DIM)
        panel.pack(fill="x")
        tk.Label(panel, text="PARAMETERS", bg=PANEL, fg=mix(CYAN, PANEL, 0.4),
                 font=(self.mono, 8, "bold")).pack(anchor="w", pady=(0, 6))
        self.cps = Stepper(panel, "CLICK RATE", 20, 1, 200, "CPS", fonts)
        self.cps.pack(anchor="w", pady=3)
        self.button = Segmented(panel, "TRIGGER", list(BUTTONS), "LEFT", fonts)
        self.button.pack(anchor="w", pady=3)
        self.delay = Stepper(panel, "ARM DELAY", 3, 0, 30, "SEC", fonts)
        self.delay.pack(anchor="w", pady=3)

        btns = tk.Frame(panel, bg=PANEL)
        btns.pack(pady=(12, 0))
        NeonButton(btns, "ENGAGE", "[ F6 ]", CYAN, self.start,
                   font=self.ui, width=160).grid(row=0, column=0, padx=(0, 8))
        NeonButton(btns, "ABORT", "[ SPACE / ESC ]", MAGENTA, self.stop,
                   font=self.ui, width=160).grid(row=0, column=1)

        tk.Label(outer, text="TARGET = CURSOR POSITION  ·  SPACE ABORTS FROM ANY WINDOW",
                 bg=BG, fg=MUTED, font=(self.mono, 7)).pack(pady=(10, 0))

        # Global keyboard listener: works even when this window isn't focused.
        self.listener = keyboard.Listener(on_press=self._on_key)
        self.listener.daemon = True
        self.listener.start()

        root.protocol("WM_DELETE_WINDOW", self.quit)
        self._tick()

    # ---- controls ------------------------------------------------------
    def _on_key(self, key):
        if key in STOP_KEYS:
            self.clicker.stop()
        elif key == START_HOTKEY:
            self.root.after(0, self.start)

    def start(self):
        if self.clicker.running:
            return
        self.rate_samples.clear()
        # Pick up any value still being typed, and take focus out of the
        # field so keystrokes don't land in it while clicking.
        cps, delay = self.cps.commit(), self.delay.commit()
        self.root.focus_set()
        self.clicker.start(BUTTONS[self.button.value], cps, delay)

    def stop(self):
        self.clicker.stop()

    def quit(self):
        self.clicker.stop()
        self.listener.stop()
        self.root.destroy()

    # ---- animation loop -------------------------------------------------
    def _tick(self):
        self.frame_no += 1
        now = time.perf_counter()
        c = self.clicker
        state = c.state

        # Measured clicks per second over the last second.
        self.rate_samples.append((now, c.clicks))
        while self.rate_samples and now - self.rate_samples[0][0] > 1.0:
            self.rate_samples.pop(0)
        rate = 0.0
        if state == "clicking" and len(self.rate_samples) > 1:
            (t0, n0), (t1, n1) = self.rate_samples[0], self.rate_samples[-1]
            rate = (n1 - n0) / max(1e-6, t1 - t0)

        blink = (self.frame_no // 15) % 2 == 0
        cursor = "▌" if blink else " "
        if state == "countdown":
            color = AMBER
            text = f"> ARMING // MOVE CURSOR TO TARGET{cursor}"
        elif state == "clicking":
            color = MAGENTA
            text = f"> FIRING // PRESS SPACE TO ABORT{cursor}"
        elif state == "stopped":
            color = LIME
            text = f"> SEQUENCE COMPLETE // {c.clicks} CLICKS{cursor}"
        elif state == "cancelled":
            color = MUTED
            text = f"> ARMING CANCELLED{cursor}"
        else:
            color = CYAN
            text = f"> STANDBY // PRESS ENGAGE OR F6{cursor}"
        self.status.config(text=text, fg=color)
        self.online.config(fg=LIME if blink or state != "clicking" else MAGENTA)

        self._draw_reactor(state, color, now, rate)
        self.root.after(33, self._tick)

    def _draw_reactor(self, state, color, now, rate):
        cv, s = self.reactor, self.SIZE
        cx = cy = s / 2
        cv.delete("all")
        t = now

        # Faint targeting grid.
        for r in (118, 66, 40):
            cv.create_oval(cx - r, cy - r, cx + r, cy + r, outline=GRID)
        cv.create_line(cx - 124, cy, cx - 84, cy, fill=GRID)
        cv.create_line(cx + 84, cy, cx + 124, cy, fill=GRID)
        cv.create_line(cx, cy - 124, cx, cy - 84, fill=GRID)
        cv.create_line(cx, cy + 84, cx, cy + 124, fill=GRID)

        # Tick ring with a rotating sweep.
        speed = {"clicking": 360, "countdown": 120}.get(state, 40)
        sweep = (t * speed) % 360
        n = 72
        for i in range(n):
            ang = i * 360 / n
            behind = (sweep - ang) % 360
            glow = max(0.0, 1 - behind / 90)
            base = 0.22 if i % 6 else 0.4
            col = mix(BG, color, base + (1 - base) * glow)
            r1 = 100 if i % 6 == 0 else 104
            a = math.radians(ang - 90)
            cv.create_line(cx + r1 * math.cos(a), cy + r1 * math.sin(a),
                           cx + 112 * math.cos(a), cy + 112 * math.sin(a),
                           fill=col, width=2)

        # Main arc ring.
        r = 90
        box = (cx - r, cy - r, cx + r, cy + r)
        cv.create_oval(*box, outline=mix(BG, color, 0.18), width=6)
        if state == "countdown":
            remaining = max(0.0, self.clicker.go_time - now)
            frac = remaining / self.clicker.delay if self.clicker.delay else 0
            cv.create_arc(*box, start=90, extent=-359.9 * frac, style="arc",
                          outline=color, width=6)
        elif state == "clicking":
            spin = -(t * 220) % 360
            for k in range(3):
                cv.create_arc(*box, start=spin + k * 120, extent=70, style="arc",
                              outline=color, width=6)
        else:
            breathe = 0.5 + 0.5 * math.sin(t * 2)
            cv.create_arc(*box, start=-(t * 30) % 360, extent=40, style="arc",
                          outline=mix(BG, color, 0.5 + 0.5 * breathe), width=6)

        # Inner core.
        ri = 74
        pulse = 0.5 + 0.5 * math.sin(t * (14 if state == "clicking" else 3))
        cv.create_oval(cx - ri, cy - ri, cx + ri, cy + ri,
                       fill=mix(BG, color, 0.05 + 0.05 * pulse),
                       outline=mix(BG, color, 0.45), width=1)

        # Centre readout.
        if state == "countdown":
            big = f"{max(0.0, self.clicker.go_time - now):.1f}"
            top, bottom = "T-MINUS", "SECONDS"
        else:
            big = f"{self.clicker.clicks:05d}"
            top = f"{rate:5.1f} CPS" if state == "clicking" else "TOTAL"
            bottom = "CLICKS"
        cv.create_text(cx, cy - 32, text=top, fill=mix(color, BG, 0.3),
                       font=(self.mono, 9, "bold"))
        cv.create_text(cx, cy + 2, text=big, fill=TEXT if state != "clicking" else color,
                       font=(self.mono, 30, "bold"))
        cv.create_text(cx, cy + 34, text=bottom, fill=mix(color, BG, 0.3),
                       font=(self.mono, 9, "bold"))


def _dark_title_bar(root):
    """Ask Windows 10/11 for a dark title bar to match the theme."""
    if sys.platform != "win32":
        return
    try:
        import ctypes
        root.update()
        hwnd = ctypes.windll.user32.GetParent(root.winfo_id())
        value = ctypes.c_int(1)
        for attr in (20, 19):  # DWMWA_USE_IMMERSIVE_DARK_MODE (new, old)
            if ctypes.windll.dwmapi.DwmSetWindowAttribute(
                    hwnd, attr, ctypes.byref(value), ctypes.sizeof(value)) == 0:
                break
    except Exception:
        pass


def main():
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
