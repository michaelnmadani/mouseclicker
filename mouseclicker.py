"""Mouse Clicker - rapidly clicks the mouse until you press the space bar.

Controls
--------
* ENGAGE button (or F6 from anywhere): starts clicking after a short countdown,
  so you have time to move the pointer to where you want to click.
* SPACE (from anywhere): stops clicking immediately.
* ESC (from anywhere): also stops clicking (backup stop key).
* Cog (bottom right): settings. Pick one of the colour themes in themes.py.

Clicks happen wherever the mouse pointer currently is.
"""

import json
import math
import os
import sys
import threading
import time
import tkinter as tk
import tkinter.font as tkfont

from pynput import keyboard, mouse

from themes import THEMES, get_theme, mix

APP_NAME = "MouseClicker"
START_HOTKEY = keyboard.Key.f6
STOP_KEYS = {keyboard.Key.space, keyboard.Key.esc}

BUTTONS = {
    "LEFT": mouse.Button.left,
    "MID": mouse.Button.middle,
    "RIGHT": mouse.Button.right,
}


def pick_font(*names):
    available = set(tkfont.families())
    for name in names:
        if name in available:
            return name
    return "TkDefaultFont"


# ---------------------------------------------------------------- settings --
def settings_path():
    """The per-user preferences file, in the usual place for each system."""
    if sys.platform == "win32":
        base = os.environ.get("APPDATA") or os.path.expanduser("~")
    elif sys.platform == "darwin":
        base = os.path.expanduser("~/Library/Application Support")
    else:
        base = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    return os.path.join(base, APP_NAME, "settings.json")


def load_settings():
    """Read saved settings. A missing or damaged file just means defaults."""
    try:
        with open(settings_path(), encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_settings(data):
    """Write settings. Failing to save (read-only disk) must not stop the app."""
    path = settings_path()
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        os.replace(tmp, path)
    except OSError:
        pass


# ---------------------------------------------------------------- theming ---
class Styler:
    """Remembers which theme colour each widget uses, so switching theme can
    repaint the whole window in place.

    A colour is given as a role name from themes.Theme ("bg", "accent", ...)
    or as a function of the theme for mixed tints.
    """

    def __init__(self, theme):
        self.theme = theme
        self._rules = []    # (widget, {tk option: role or function})
        self._repaint = []  # redraw callbacks for widgets that draw themselves

    def color(self, spec):
        return spec(self.theme) if callable(spec) else getattr(self.theme, spec)

    def apply(self, widget, **options):
        self._rules.append((widget, options))
        widget.configure(**{k: self.color(v) for k, v in options.items()})
        return widget

    def on_change(self, callback):
        self._repaint.append(callback)

    def set_theme(self, theme):
        self.theme = theme
        for widget, options in self._rules:
            widget.configure(**{k: self.color(v) for k, v in options.items()})
        for callback in self._repaint:
            callback()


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

    def _pause(self, seconds):
        """Wait between clicks, returning early if stopped.

        Uses time.sleep in short slices rather than Event.wait: on Windows,
        Event.wait rounds up to the system timer (about 15 ms), which would
        cap the rate near 64 clicks a second however high it was set.
        time.sleep has used a high-resolution timer there since Python 3.11.
        """
        end = time.perf_counter() + seconds
        while not self._stop.is_set():
            remaining = end - time.perf_counter()
            if remaining <= 0:
                return
            time.sleep(min(remaining, 0.02))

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
                self._pause(sleep_for)
            else:
                # We fell behind; reset the schedule instead of bursting.
                next_time = time.perf_counter()
        self.state = "stopped"


# ---------------------------------------------------------------- widgets ---
class NeonButton(tk.Canvas):
    """Flat button with chamfered corners and a glowing outline."""

    def __init__(self, master, st, text, sub, role, command, width=180, height=58, font=None):
        super().__init__(master, width=width, height=height,
                         highlightthickness=0, cursor="hand2")
        self.st, self.role = st, role
        self.text, self.sub, self.command = text, sub, command
        self.w, self.h, self.font = width, height, font
        self.hover = False
        self.bind("<Enter>", lambda e: self._set_hover(True))
        self.bind("<Leave>", lambda e: self._set_hover(False))
        self.bind("<ButtonRelease-1>", lambda e: self.command())
        st.apply(self, bg="panel")
        st.on_change(self.draw)
        self.draw()

    def _set_hover(self, value):
        self.hover = value
        self.draw()

    def draw(self):
        t = self.st.theme
        color = getattr(t, self.role)
        self.delete("all")
        w, h, k = self.w - 2, self.h - 2, 12
        pts = [1 + k, 1, w, 1, w, h - k, w - k, h, 1, h, 1, 1 + k]
        fill = mix(t.panel, color, 0.28 if self.hover else 0.10)
        self.create_polygon(pts, fill=fill, outline=color, width=2)
        # Corner accent.
        self.create_line(w - 18, h - 4, w - 4, h - 18, fill=color, width=2)
        label = t.text if self.hover else color
        self.create_text(self.w / 2, self.h / 2 - 7, text=self.text,
                         fill=label, font=(self.font, 14, "bold"))
        self.create_text(self.w / 2, self.h / 2 + 13, text=self.sub,
                         fill=label, font=(self.font, 8))


class CogButton(tk.Canvas):
    """The settings cog. Lit up while the settings panel is open."""

    SIZE = 30

    def __init__(self, master, st, command):
        super().__init__(master, width=self.SIZE, height=self.SIZE,
                         highlightthickness=0, cursor="hand2")
        self.st, self.command = st, command
        self.hover = False
        self.active = False
        self.bind("<Enter>", lambda e: self._set_hover(True))
        self.bind("<Leave>", lambda e: self._set_hover(False))
        self.bind("<ButtonRelease-1>", lambda e: self.command())
        st.apply(self, bg="bg")
        st.on_change(self.draw)
        self.draw()

    def _set_hover(self, value):
        self.hover = value
        self.draw()

    def set_active(self, value):
        self.active = value
        self.draw()

    def draw(self):
        t = self.st.theme
        s, c = self.SIZE, self.SIZE / 2
        self.delete("all")
        if self.active or self.hover:
            self.create_oval(1, 1, s - 2, s - 2,
                             fill=mix(t.bg, t.accent, 0.28 if self.active else 0.14),
                             outline=t.accent if self.active else "")
        color = t.text if (self.active or self.hover) else t.muted
        for i in range(8):  # teeth
            a = math.radians(i * 45)
            self.create_line(c + 6.5 * math.cos(a), c + 6.5 * math.sin(a),
                             c + 10.5 * math.cos(a), c + 10.5 * math.sin(a),
                             fill=color, width=3)
        self.create_oval(c - 6, c - 6, c + 6, c + 6, outline=color, width=3)


class Stepper(tk.Frame):
    """Label + [ - ] value [ + ] control with press-and-hold repeat."""

    def __init__(self, master, st, label, value, lo, hi, unit, fonts):
        super().__init__(master)
        self.st = st
        self.value, self.lo, self.hi, self.unit = value, lo, hi, unit
        self._repeat_job = None
        ui, mono = fonts
        st.apply(self, bg="panel")

        name = tk.Label(self, text=label, font=(ui, 9, "bold"), anchor="w", width=16)
        st.apply(name, bg="panel", fg="muted").grid(row=0, column=0, sticky="w")
        self.minus = self._arrow("−", -1, ui)
        self.minus.grid(row=0, column=1)

        # Typeable field: [ 20  CPS ] inside one glowing box.
        self.box = tk.Frame(self, highlightthickness=1)
        st.apply(self.box, bg="bg", highlightbackground="dim", highlightcolor="accent")
        self.box.grid(row=0, column=2, padx=4)
        self.text = tk.StringVar()
        digits = len(str(hi))
        vcmd = (self.register(lambda s: s == "" or (s.isdigit() and len(s) <= digits)), "%P")
        self.entry = tk.Entry(self.box, textvariable=self.text, width=4, justify="right",
                              relief="flat", bd=0, highlightthickness=0,
                              font=(mono, 13, "bold"), validate="key", validatecommand=vcmd)
        st.apply(self.entry, bg="bg", fg="accent", insertbackground="accent",
                 selectbackground=lambda t: mix(t.bg, t.accent, 0.3),
                 selectforeground="text")
        self.entry.pack(side="left", padx=(6, 2), ipady=2)
        units = tk.Label(self.box, text=unit, width=3, anchor="w", font=(mono, 9, "bold"))
        st.apply(units, bg="bg", fg="muted").pack(side="left", padx=(0, 6))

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
        b = tk.Label(self, text=text, font=(ui, 13, "bold"), width=2,
                     cursor="hand2", highlightthickness=1)
        self.st.apply(b, bg="panel", fg="accent", highlightbackground="dim")
        b.bind("<ButtonPress-1>", lambda e: self._press(direction))
        b.bind("<ButtonRelease-1>", lambda e: self._release())
        b.bind("<Enter>", lambda e: b.config(
            bg=mix(self.st.theme.panel, self.st.theme.accent, 0.18)))
        b.bind("<Leave>", lambda e: (b.config(bg=self.st.theme.panel), self._release()))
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

    def __init__(self, master, st, label, options, value, fonts):
        super().__init__(master)
        self.st = st
        ui, mono = fonts
        self.value = value
        self.cells = {}
        st.apply(self, bg="panel")
        name = tk.Label(self, text=label, font=(ui, 9, "bold"), anchor="w", width=16)
        st.apply(name, bg="panel", fg="muted").grid(row=0, column=0, sticky="w")
        row = st.apply(tk.Frame(self), bg="panel")
        row.grid(row=0, column=1)
        for i, opt in enumerate(options):
            cell = tk.Label(row, text=opt, font=(mono, 9, "bold"), width=6,
                            cursor="hand2", highlightthickness=1, pady=3)
            cell.grid(row=0, column=i, padx=(0 if i == 0 else 3, 0))
            cell.bind("<Button-1>", lambda e, o=opt: self.select(o))
            self.cells[opt] = cell
        st.on_change(lambda: self.select(self.value))
        self.select(value)

    def select(self, opt):
        t = self.st.theme
        self.value = opt
        for name, cell in self.cells.items():
            on = name == opt
            cell.config(bg=mix(t.panel, t.accent, 0.25) if on else t.bg,
                        fg=t.text if on else t.muted,
                        highlightbackground=t.accent if on else t.dim)


class ThemeTile(tk.Canvas):
    """One theme in the picker, drawn in that theme's own colours."""

    HEIGHT = 34

    def __init__(self, master, theme, font, on_pick, on_hover):
        super().__init__(master, width=120, height=self.HEIGHT, bg=theme.bg,
                         highlightthickness=0, cursor="hand2")
        self.theme, self.font = theme, font
        self.selected = False
        self.hover = False
        self.bind("<Configure>", lambda e: self.draw())
        self.bind("<Button-1>", lambda e: on_pick(theme.key))
        self.bind("<Enter>", lambda e: (self._set_hover(True), on_hover(theme)))
        self.bind("<Leave>", lambda e: (self._set_hover(False), on_hover(None)))

    def _set_hover(self, value):
        self.hover = value
        self.draw()

    def set_selected(self, value):
        if value != self.selected:
            self.selected = value
            self.draw()

    def draw(self):
        t = self.theme
        w, h = max(self.winfo_width(), 60), self.HEIGHT
        self.delete("all")
        if self.selected:
            self.create_rectangle(1, 1, w - 2, h - 2, outline=t.accent, width=2)
        else:
            self.create_rectangle(0, 0, w - 1, h - 1,
                                  outline=t.muted if self.hover else t.dim)
        x = w - 10
        for color in (t.done, t.fire, t.arm, t.accent):  # drawn right to left
            self.create_rectangle(x - 6, h / 2 - 7, x, h / 2 + 7, fill=color, outline="")
            x -= 8
        # Use a smaller font if the name would run into the swatches.
        name, room = t.name.upper(), x - 4 - 10
        size = 9 if tkfont.Font(family=self.font, size=9, weight="bold").measure(name) <= room else 8
        self.create_text(10, h / 2, text=name, anchor="w",
                         fill=t.text, font=(self.font, size, "bold"))


class SettingsPanel(tk.Frame):
    """Full-window settings view, opened from the cog. Currently: themes."""

    def __init__(self, root, st, fonts, current, on_pick, on_close):
        super().__init__(root, padx=14, pady=12)
        self.st = st
        self.current = current
        ui, mono = fonts
        st.apply(self, bg="bg")

        head = st.apply(tk.Frame(self), bg="bg")
        head.pack(fill="x")
        title = tk.Label(head, text="◢ SETTINGS", font=(ui, 16, "bold"))
        st.apply(title, bg="bg", fg="accent").pack(side="left")
        close = tk.Label(head, text="✕", font=(ui, 14, "bold"), cursor="hand2", padx=4)
        st.apply(close, bg="bg", fg="muted").pack(side="right")
        close.bind("<Button-1>", lambda e: on_close())
        close.bind("<Enter>", lambda e: close.config(fg=st.theme.text))
        close.bind("<Leave>", lambda e: close.config(fg=st.theme.muted))
        st.apply(tk.Frame(self, height=1), bg="dim").pack(fill="x", pady=(6, 10))

        row = st.apply(tk.Frame(self), bg="bg")
        row.pack(fill="x", pady=(0, 6))
        label = tk.Label(row, text="THEME", font=(mono, 8, "bold"))
        st.apply(label, bg="bg", fg=lambda t: mix(t.accent, t.bg, 0.15)).pack(side="left")
        count = tk.Label(row, text=f"{len(THEMES)} TO CHOOSE FROM", font=(mono, 8))
        st.apply(count, bg="bg", fg="muted").pack(side="right")

        grid = st.apply(tk.Frame(self), bg="bg")
        grid.pack(fill="x")
        grid.columnconfigure((0, 1), weight=1, uniform="tiles")
        self.tiles = {}
        for i, theme in enumerate(THEMES.values()):
            tile = ThemeTile(grid, theme, ui, on_pick, self._describe)
            tile.grid(row=i // 2, column=i % 2, sticky="ew",
                      padx=(0, 3) if i % 2 == 0 else (3, 0), pady=3)
            self.tiles[theme.key] = tile

        # Description of the theme under the pointer (or the one in use).
        # Two lines high so the layout doesn't jump when the text wraps.
        self.note = tk.Label(self, font=(ui, 9), anchor="nw", justify="left", height=2)
        st.apply(self.note, bg="bg", fg="muted").pack(fill="x", pady=(8, 0))
        self.note.bind("<Configure>", lambda e: self.note.config(wraplength=e.width))

        foot = st.apply(tk.Frame(self), bg="bg")
        foot.pack(fill="x", side="bottom")
        hint = tk.Label(foot, text="YOUR CHOICE IS SAVED AUTOMATICALLY\nARROW KEYS BROWSE  ·  ESC CLOSES",
                        font=(mono, 7), justify="left")
        st.apply(hint, bg="bg", fg="muted").pack(side="left")
        self.cog = CogButton(foot, st, on_close)
        self.cog.set_active(True)
        self.cog.pack(side="right")

        self.select(current)

    def _describe(self, theme):
        theme = theme or THEMES[self.current]
        self.note.config(text=f"{theme.name}: {theme.note}")

    def select(self, key):
        self.current = key
        for name, tile in self.tiles.items():
            tile.set_selected(name == key)
        self._describe(None)


# ---------------------------------------------------------------- app -------
class App:
    SIZE = 250  # reactor diameter area

    def __init__(self, root):
        self.root = root
        self.clicker = Clicker()
        self.frame_no = 0
        self.rate_samples = []

        self.settings = load_settings()
        self.theme_key = get_theme(self.settings.get("theme")).key
        self.st = st = Styler(THEMES[self.theme_key])

        self.ui = pick_font("Bahnschrift", "Segoe UI", "Helvetica Neue", "DejaVu Sans")
        self.mono = pick_font("Cascadia Mono", "Consolas", "Menlo", "DejaVu Sans Mono")
        fonts = (self.ui, self.mono)

        root.title("Mouse Clicker")
        root.resizable(False, False)
        root.attributes("-topmost", True)
        st.apply(root, bg="bg")

        outer = st.apply(tk.Frame(root, padx=14, pady=12), bg="bg")
        outer.pack()

        # Header ---------------------------------------------------------
        head = st.apply(tk.Frame(outer), bg="bg")
        head.pack(fill="x")
        title = tk.Label(head, text="◢ AUTOCLICK", font=(self.ui, 16, "bold"))
        st.apply(title, bg="bg", fg="accent").pack(side="left")
        sub = tk.Label(head, text="// CORE", font=(self.ui, 16))
        st.apply(sub, bg="bg", fg="muted").pack(side="left", padx=(6, 0))
        self.online = tk.Label(head, text="● ONLINE", font=(self.mono, 9, "bold"))
        st.apply(self.online, bg="bg").pack(side="right")
        st.apply(tk.Frame(outer, height=1), bg="dim").pack(fill="x", pady=(6, 10))

        # Reactor display ------------------------------------------------
        self.reactor = tk.Canvas(outer, width=self.SIZE, height=self.SIZE,
                                 highlightthickness=0)
        st.apply(self.reactor, bg="bg").pack()

        # Status line ----------------------------------------------------
        self.status = tk.Label(outer, font=(self.mono, 10, "bold"))
        st.apply(self.status, bg="bg").pack(pady=(6, 10))

        # Parameters panel -----------------------------------------------
        panel = tk.Frame(outer, padx=14, pady=12, highlightthickness=1)
        st.apply(panel, bg="panel", highlightbackground="dim").pack(fill="x")
        heading = tk.Label(panel, text="PARAMETERS", font=(self.mono, 8, "bold"))
        st.apply(heading, bg="panel",
                 fg=lambda t: mix(t.accent, t.panel, 0.15)).pack(anchor="w", pady=(0, 6))
        self.cps = Stepper(panel, st, "CLICK RATE", 20, 1, 200, "CPS", fonts)
        self.cps.pack(anchor="w", pady=3)
        self.button = Segmented(panel, st, "TRIGGER", list(BUTTONS), "LEFT", fonts)
        self.button.pack(anchor="w", pady=3)
        self.delay = Stepper(panel, st, "ARM DELAY", 3, 0, 30, "SEC", fonts)
        self.delay.pack(anchor="w", pady=3)

        btns = st.apply(tk.Frame(panel), bg="panel")
        btns.pack(pady=(12, 0))
        NeonButton(btns, st, "ENGAGE", "[ F6 ]", "accent", self.start,
                   font=self.ui, width=160).grid(row=0, column=0, padx=(0, 8))
        NeonButton(btns, st, "ABORT", "[ SPACE / ESC ]", "fire", self.stop,
                   font=self.ui, width=160).grid(row=0, column=1)

        # Footer: reminders on the left, settings cog bottom right ---------
        foot = st.apply(tk.Frame(outer), bg="bg")
        foot.pack(fill="x", pady=(8, 0))
        hint = tk.Label(foot, text="TARGET = CURSOR POSITION\nSPACE ABORTS FROM ANY WINDOW",
                        font=(self.mono, 7), justify="left")
        st.apply(hint, bg="bg", fg="muted").pack(side="left")
        self.cog = CogButton(foot, st, self.toggle_settings)
        self.cog.pack(side="right")

        # Settings view, laid over the main view when the cog is clicked ----
        self.panel_open = False
        self.settings_panel = SettingsPanel(root, st, fonts, self.theme_key,
                                            self.set_theme, self.close_settings)
        self._fit_window(outer)
        root.bind("<Escape>", lambda e: self.close_settings())
        for key, step in (("<Left>", -1), ("<Right>", 1), ("<Up>", -2), ("<Down>", 2)):
            root.bind(key, lambda e, s=step: self._browse_themes(s))

        # Global keyboard listener: works even when this window isn't focused.
        self.listener = keyboard.Listener(on_press=self._on_key)
        self.listener.daemon = True
        self.listener.start()

        root.protocol("WM_DELETE_WINDOW", self.quit)
        root.update()
        set_title_bar(root, st.theme.dark)
        self._tick()

    def _fit_window(self, outer):
        """Make sure the window is big enough for the settings view too."""
        self.root.update_idletasks()
        w = max(outer.winfo_reqwidth(), self.settings_panel.winfo_reqwidth())
        h = max(outer.winfo_reqheight(), self.settings_panel.winfo_reqheight())
        self.root.geometry(f"{w}x{h}")

    # ---- settings ------------------------------------------------------
    def toggle_settings(self):
        if self.panel_open:
            self.close_settings()
        else:
            self.open_settings()

    def open_settings(self):
        self.panel_open = True
        self.root.focus_set()  # so arrow keys browse themes, not a number box
        self.settings_panel.place(x=0, y=0, relwidth=1, relheight=1)
        self.settings_panel.lift()

    def close_settings(self):
        self.panel_open = False
        self.settings_panel.place_forget()

    def set_theme(self, key):
        theme = get_theme(key)
        if theme.key == self.theme_key:
            return
        self.theme_key = theme.key
        self.st.set_theme(theme)
        self.settings_panel.select(theme.key)
        set_title_bar(self.root, theme.dark)
        self.settings["theme"] = theme.key
        save_settings(self.settings)

    def _browse_themes(self, step):
        if not self.panel_open:
            return
        keys = list(THEMES)
        i = keys.index(self.theme_key) + step
        if 0 <= i < len(keys):
            self.set_theme(keys[i])

    # ---- controls ------------------------------------------------------
    def _on_key(self, key):
        if key in STOP_KEYS:
            self.clicker.stop()
        elif key == START_HOTKEY:
            self.root.after(0, self.start)

    def start(self):
        if self.clicker.running:
            return
        self.close_settings()  # show the dial while it runs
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
        t = self.st.theme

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
            color = t.arm
            text = f"> ARMING // MOVE CURSOR TO TARGET{cursor}"
        elif state == "clicking":
            color = t.fire
            text = f"> FIRING // PRESS SPACE TO ABORT{cursor}"
        elif state == "stopped":
            color = t.done
            text = f"> SEQUENCE COMPLETE // {c.clicks} CLICKS{cursor}"
        elif state == "cancelled":
            color = t.muted
            text = f"> ARMING CANCELLED{cursor}"
        else:
            color = t.accent
            text = f"> STANDBY // PRESS ENGAGE OR F6{cursor}"
        self.status.config(text=text, fg=color)
        self.online.config(fg=t.done if blink or state != "clicking" else t.fire)

        self._draw_reactor(state, color, now, rate)
        self.root.after(33, self._tick)

    def _draw_reactor(self, state, color, now, rate):
        cv, s = self.reactor, self.SIZE
        theme = self.st.theme
        bg = theme.bg
        cx = cy = s / 2
        cv.delete("all")
        t = now

        # Faint targeting grid.
        for r in (118, 66, 40):
            cv.create_oval(cx - r, cy - r, cx + r, cy + r, outline=theme.grid)
        cv.create_line(cx - 124, cy, cx - 84, cy, fill=theme.grid)
        cv.create_line(cx + 84, cy, cx + 124, cy, fill=theme.grid)
        cv.create_line(cx, cy - 124, cx, cy - 84, fill=theme.grid)
        cv.create_line(cx, cy + 84, cx, cy + 124, fill=theme.grid)

        # Tick ring with a rotating sweep.
        speed = {"clicking": 360, "countdown": 120}.get(state, 40)
        sweep = (t * speed) % 360
        n = 72
        for i in range(n):
            ang = i * 360 / n
            behind = (sweep - ang) % 360
            glow = max(0.0, 1 - behind / 90)
            base = 0.22 if i % 6 else 0.4
            col = mix(bg, color, base + (1 - base) * glow)
            r1 = 100 if i % 6 == 0 else 104
            a = math.radians(ang - 90)
            cv.create_line(cx + r1 * math.cos(a), cy + r1 * math.sin(a),
                           cx + 112 * math.cos(a), cy + 112 * math.sin(a),
                           fill=col, width=2)

        # Main arc ring.
        r = 90
        box = (cx - r, cy - r, cx + r, cy + r)
        cv.create_oval(*box, outline=mix(bg, color, 0.18), width=6)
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
                          outline=mix(bg, color, 0.5 + 0.5 * breathe), width=6)

        # Inner core.
        ri = 74
        pulse = 0.5 + 0.5 * math.sin(t * (14 if state == "clicking" else 3))
        cv.create_oval(cx - ri, cy - ri, cx + ri, cy + ri,
                       fill=mix(bg, color, 0.05 + 0.05 * pulse),
                       outline=mix(bg, color, 0.45), width=1)

        # Centre readout.
        if state == "countdown":
            big = f"{max(0.0, self.clicker.go_time - now):.1f}"
            top, bottom = "T-MINUS", "SECONDS"
        else:
            big = f"{self.clicker.clicks:05d}"
            top = f"{rate:5.1f} CPS" if state == "clicking" else "TOTAL"
            bottom = "CLICKS"
        cv.create_text(cx, cy - 32, text=top, fill=color, font=(self.mono, 9, "bold"))
        cv.create_text(cx, cy + 2, text=big,
                       fill=theme.text if state != "clicking" else color,
                       font=(self.mono, 30, "bold"))
        cv.create_text(cx, cy + 34, text=bottom, fill=color, font=(self.mono, 9, "bold"))


def set_title_bar(root, dark):
    """Match the Windows 10/11 title bar to the theme (dark or light)."""
    if sys.platform != "win32":
        return
    try:
        import ctypes
        hwnd = ctypes.windll.user32.GetParent(root.winfo_id())
        value = ctypes.c_int(1 if dark else 0)
        for attr in (20, 19):  # DWMWA_USE_IMMERSIVE_DARK_MODE (new, old)
            if ctypes.windll.dwmapi.DwmSetWindowAttribute(
                    hwnd, attr, ctypes.byref(value), ctypes.sizeof(value)) == 0:
                break
        # Ask Windows to redraw the frame so a theme change shows at once:
        # SWP_NOSIZE | SWP_NOMOVE | SWP_NOZORDER | SWP_FRAMECHANGED.
        ctypes.windll.user32.SetWindowPos(hwnd, 0, 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0004 | 0x0020)
    except Exception:
        pass


def main():
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
