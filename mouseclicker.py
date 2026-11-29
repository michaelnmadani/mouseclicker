"""Mouse Clicker - rapidly clicks the mouse until you press the stop key.

Controls (the keys can be changed in Settings)
----------------------------------------------
* ENGAGE button (or F6 from anywhere): starts clicking after a short countdown,
  so you have time to move the pointer to where you want to click.
* SPACE (from anywhere): stops clicking immediately. ESC stops too.
* Cog (bottom right): settings.

This file is the main window. The rest of the app:
    engine.py         the clicking itself (background thread)
    config.py         settings: defaults, validation, the settings file
    settings_view.py  the Settings panel
    widgets.py        the custom buttons, switches and number boxes
    themes.py         the colour themes
    winutil.py        Windows-specific helpers
"""

import math
import queue
import time
import tkinter as tk
from collections import namedtuple

from pynput import keyboard

import config
import winutil
from engine import BUTTONS, Clicker, Run
from settings_view import SettingsPanel
from themes import THEMES, get_theme, mix
from version import UPDATE_URL
from widgets import IconButton, NeonButton, Segmented, Stepper, Styler, pick_font

UNIT_LABELS = {"ms": "MS", "s": "SEC", "min": "MIN"}

# What the key listener needs to know, swapped in whole when settings change.
Keys = namedtuple("Keys", "start stop esc start_stops hold block stop_vks")


# ---------------------------------------------------------------- hotkeys ---
def key_name(key):
    """A name for a key that can be saved, or None if it can't be a hotkey."""
    if isinstance(key, keyboard.Key):
        return key.name
    char = getattr(key, "char", None)
    if char and len(char) == 1 and char.isascii() and char.isalnum():
        return char.lower()
    return None


def key_exists(name):
    return name in keyboard.Key.__members__ or (
        len(name) == 1 and name.isascii() and name.isalnum())


def key_label(name):
    return name.upper().replace("_", " ")


def key_vk(name):
    """The Windows virtual-key code for a hotkey (used to block it), or None."""
    try:
        if name in keyboard.Key.__members__:
            return keyboard.Key[name].value.vk
        return ord(name.upper())
    except Exception:
        return None


# The display scale the system reported when the app first opened, in Tk's
# units. Kept so "Auto" can go back to it after a manual scale was used.
_system_scaling = None


# ---------------------------------------------------------------- app -------
class App:
    SIZE = 250            # the dial's drawing area at 100%
    MINI = (280, 50)      # the mini window at 100%

    def __init__(self, root, settings):
        self.root = root
        self.settings = s = settings
        self.restart = False      # set when the window should be rebuilt
        self.clicker = Clicker()
        self.frame_no = 0
        self.rate_samples = []
        self.panel_open = False
        self.mini_on = False
        self._auto_mini = False
        self._last_state = "idle"
        self._flash_text, self._flash_until = "", 0.0
        self._jobs = {}           # name -> pending timer, cancelled on close
        self.picking_left = 0     # seconds left while picking a fixed spot
        self.capturing = None     # the hotkey setting being chosen, if any
        self.events = queue.SimpleQueue()  # from the key listener to the window
        self._pressed = {}        # key name -> time of its last press event
        self._hold_down = False
        self._swallow_vk = None

        for key in ("start_key", "stop_key"):
            if not key_exists(s[key]):
                s[key] = config.DEFAULTS[key]

        # Display scale: "auto" uses what the system reported to Tk.
        global _system_scaling
        if _system_scaling is None:
            _system_scaling = float(root.tk.call("tk", "scaling"))
        root.tk.call("tk", "scaling", _system_scaling if s["scale"] == "auto"
                     else s["scale"] / 100 * 96 / 72)
        k = float(root.tk.call("tk", "scaling")) * 72 / 96
        k = 1.0 if abs(k - 1) < 0.06 else max(0.75, min(4.0, round(k, 3)))

        self.theme_key = self._effective_theme()
        self.st = st = Styler(THEMES[self.theme_key], k)
        self.ui = pick_font("Bahnschrift", "Segoe UI", "Helvetica Neue", "DejaVu Sans")
        self.mono = pick_font("Cascadia Mono", "Consolas", "Menlo", "DejaVu Sans Mono")
        self.fonts = fonts = (self.ui, self.mono)
        px, line = st.px, st.px(1) or 1

        root.title("Mouse Clicker")
        root.resizable(False, False)
        root.attributes("-topmost", s["always_on_top"])
        st.apply(root, bg="bg")

        self.outer = outer = st.apply(tk.Frame(root, padx=px(14), pady=px(12)), bg="bg")
        outer.pack()

        # Header ---------------------------------------------------------
        head = st.apply(tk.Frame(outer), bg="bg")
        head.pack(fill="x")
        title = tk.Label(head, text="◢ AUTOCLICK", font=(self.ui, 16, "bold"))
        st.apply(title, bg="bg", fg="accent").pack(side="left")
        sub = tk.Label(head, text="// CORE", font=(self.ui, 16))
        st.apply(sub, bg="bg", fg="muted").pack(side="left", padx=st.pad(6, 0))
        self.online = tk.Label(head, text="● ONLINE", font=(self.mono, 9, "bold"))
        st.apply(self.online, bg="bg").pack(side="right")
        st.apply(tk.Frame(outer, height=line), bg="dim").pack(fill="x", pady=st.pad(6, 10))

        # Dial -----------------------------------------------------------
        self.reactor = tk.Canvas(outer, width=px(self.SIZE), height=px(self.SIZE),
                                 highlightthickness=0)
        st.apply(self.reactor, bg="bg").pack()

        # Status line ----------------------------------------------------
        self.status = tk.Label(outer, font=(self.mono, 10, "bold"))
        st.apply(self.status, bg="bg").pack(pady=st.pad(6, 10))

        # Parameters panel -----------------------------------------------
        panel = tk.Frame(outer, padx=px(14), pady=px(12), highlightthickness=line)
        st.apply(panel, bg="panel", highlightbackground="dim").pack(fill="x")
        heading = tk.Label(panel, text="PARAMETERS", font=(self.mono, 8, "bold"))
        st.apply(heading, bg="panel",
                 fg=lambda t: mix(t.accent, t.panel, 0.15)).pack(anchor="w", pady=st.pad(0, 6))
        self.rate = Stepper(panel, st, "CLICK RATE", s["cps"], 1, 200, "CPS", fonts,
                            on_change=self._rate_changed)
        self.rate.pack(anchor="w", pady=px(3))
        self._setup_rate()
        self.button = Segmented(panel, st, "TRIGGER", list(BUTTONS), s["button"], fonts,
                                on_change=lambda v: self._value_changed("button", v))
        self.button.pack(anchor="w", pady=px(3))
        self.delay = Stepper(panel, st, "ARM DELAY", s["delay"], 0, 30, "SEC", fonts,
                             on_change=lambda v: self._value_changed("delay", v))
        self.delay.pack(anchor="w", pady=px(3))

        btns = st.apply(tk.Frame(panel), bg="panel")
        btns.pack(pady=st.pad(12, 0))
        self.engage = NeonButton(btns, st, "ENGAGE", "", "accent", self.start, font=self.ui)
        self.engage.grid(row=0, column=0, padx=st.pad(0, 8))
        self.abort = NeonButton(btns, st, "ABORT", "", "fire", self.stop, font=self.ui)
        self.abort.grid(row=0, column=1)

        # Footer: reminders on the left; mini and settings bottom right -----
        foot = st.apply(tk.Frame(outer), bg="bg")
        foot.pack(fill="x", pady=st.pad(8, 0))
        self.hint = tk.Label(foot, font=(self.mono, 7), justify="left")
        st.apply(self.hint, bg="bg", fg="muted").pack(side="left")
        self.cog = IconButton(foot, st, "cog", self.toggle_settings)
        self.cog.pack(side="right")
        IconButton(foot, st, "mini", lambda: self.set_mini(True)).pack(
            side="right", padx=st.pad(0, 2))

        # Mini window: a small bar shown in place of everything else ---------
        self.mini = mini = st.apply(tk.Frame(root, padx=px(10), pady=px(6)), bg="bg")
        self.mini_dot = tk.Label(mini, text="●", font=(self.mono, 11))
        st.apply(self.mini_dot, bg="bg").pack(side="left")
        self.mini_count = tk.Label(mini, font=(self.mono, 17, "bold"))
        st.apply(self.mini_count, bg="bg", fg="text").pack(side="left", padx=st.pad(6, 8))
        self.mini_status = tk.Label(mini, font=(self.mono, 8, "bold"), anchor="w")
        st.apply(self.mini_status, bg="bg").pack(side="left", fill="x", expand=True)
        IconButton(mini, st, "expand", lambda: self.set_mini(False)).pack(side="right")

        # Settings view, laid over the main view when the cog is clicked ----
        self.panel = SettingsPanel(root, self, st, fonts)
        self._fit_window()
        self._refresh_labels()
        self._sync_keys()

        root.bind("<Escape>", lambda e: self.close_settings())
        for key, step in (("<Left>", -1), ("<Right>", 1), ("<Up>", -2), ("<Down>", 2)):
            root.bind(key, lambda e, n=step: self._browse_themes(n))

        # Global keyboard listener: works even when this window isn't focused.
        self.listener = keyboard.Listener(on_press=self._on_press,
                                          on_release=self._on_release,
                                          win32_event_filter=self._win32_filter)
        self.listener.daemon = True
        self.listener.start()

        root.protocol("WM_DELETE_WINDOW", self.quit)
        root.update()
        winutil.set_title_bar(root, st.theme.dark)
        self._poll()
        self._watch_system()
        self._tick()

    # ---- window --------------------------------------------------------
    def _fit_window(self):
        """Size the window for the main view and the settings view."""
        self.root.update_idletasks()
        self.full_w = max(self.outer.winfo_reqwidth(), self.panel.winfo_reqwidth())
        self.full_h = max(self.outer.winfo_reqheight(), self.panel.winfo_reqheight())
        self.root.geometry(f"{self.full_w}x{self.full_h}")

    def set_mini(self, on):
        """Swap between the full window and the small bar."""
        self.mini_on = on
        if not on:
            self._auto_mini = False
        if on:
            self.close_settings()
            self.mini.place(x=0, y=0, relwidth=1, relheight=1)
            self.mini.lift()
            self.root.geometry(f"{self.st.px(self.MINI[0])}x{self.st.px(self.MINI[1])}")
        else:
            self.mini.place_forget()
            self.root.geometry(f"{self.full_w}x{self.full_h}")

    def _update_avoid_rect(self):
        """Tell the engine where this window is, so it can hold fire over it."""
        root, px = self.root, self.st.px
        try:
            if root.state() != "normal":
                self.clicker.avoid_rect = None
                return
            x, y = root.winfo_rootx(), root.winfo_rooty()
            # Allow for the title bar and frame around the client area.
            self.clicker.avoid_rect = (x - px(10), y - px(40),
                                       x + root.winfo_width() + px(10),
                                       y + root.winfo_height() + px(10))
        except tk.TclError:
            self.clicker.avoid_rect = None

    def _later(self, name, ms, callback):
        """Run ``callback`` after ``ms``, replacing any pending timer of that name."""
        self._cancel(name)
        def run():
            self._jobs.pop(name, None)
            callback()
        self._jobs[name] = self.root.after(ms, run)

    def _cancel(self, name):
        job = self._jobs.pop(name, None)
        if job:
            self.root.after_cancel(job)

    def _restart(self):
        """Rebuild the window (used when the display scale changes)."""
        self.restart = True
        self.quit()

    def quit(self):
        self.clicker.stop()
        self.listener.stop()
        for name in list(self._jobs):
            self._cancel(name)
        config.save(self.settings)
        self.root.destroy()

    # ---- settings ------------------------------------------------------
    def _save_soon(self):
        """Save shortly, so holding + on a number doesn't write the file 20 times."""
        self._later("save", 400, lambda: config.save(self.settings))

    def change(self, key, value):
        """Called by the Settings view when a setting is changed."""
        s = self.settings
        s[key] = value
        if key in ("rate_mode", "interval_unit"):
            s["interval_value"] = config.clamp_interval(s["interval_value"], s["interval_unit"])
            self._setup_rate()
        elif key == "always_on_top":
            self.root.attributes("-topmost", value)
        elif key == "follow_system":
            self._apply_theme()
            self.panel.refresh()
        self._refresh_labels()
        self._sync_keys()
        self._save_soon()
        if key == "scale":
            self._restart()

    def _value_changed(self, key, value):
        self.settings[key] = value
        self._save_soon()

    def _rate_changed(self, value):
        self._value_changed("cps" if self.settings["rate_mode"] == "cps" else "interval_value",
                            value)

    def _setup_rate(self):
        """Show the first row as clicks per second or as an interval."""
        s = self.settings
        if s["rate_mode"] == "cps":
            self.rate.setup("CLICK RATE", s["cps"], 1, 200, "CPS")
        else:
            lo, hi = config.INTERVAL_RANGES[s["interval_unit"]]
            self.rate.setup("CLICK EVERY", s["interval_value"], lo, hi,
                            UNIT_LABELS[s["interval_unit"]])

    def _refresh_labels(self):
        """Update every label that names a hotkey or the click target."""
        s = self.settings
        start, stop = key_label(s["start_key"]), key_label(s["stop_key"])
        hold = s["activation"] == "hold"
        self.engage.set_sub(f"[ HOLD {start} ]" if hold else f"[ {start} ]")
        esc = s["esc_stops"] and s["stop_key"] != "esc"
        self.abort.set_sub(f"[ {stop} / ESC ]" if esc else f"[ {stop} ]")
        if s["position_mode"] == "fixed":
            spot = s["fixed_spot"]
            target = f"FIXED SPOT {spot[0]}, {spot[1]}" if spot else "FIXED SPOT (NOT SET)"
        else:
            target = "CURSOR POSITION"
        self.hint.config(text=f"TARGET = {target}\n{stop} ABORTS FROM ANY WINDOW")

    def key_label(self, name):
        return key_label(name)

    def toggle_settings(self):
        if self.panel_open:
            self.close_settings()
        else:
            self.open_settings()

    def open_settings(self):
        self.panel_open = True
        self.root.focus_set()  # so arrow keys browse themes, not a number box
        self.panel.place(x=0, y=0, relwidth=1, relheight=1)
        self.panel.lift()

    def close_settings(self):
        if not self.panel_open:
            return
        self.panel_open = False
        self.cancel_capture()
        self.cancel_pick(refresh=False)
        self.root.focus_set()   # commits a number still being typed
        self.panel.place_forget()

    # ---- themes --------------------------------------------------------
    def _effective_theme(self):
        s = self.settings
        if s["follow_system"]:
            dark = winutil.system_prefers_dark()
            if dark is not None:
                return s["dark_theme"] if dark else s["light_theme"]
        return s["theme"]

    def _apply_theme(self):
        key = self._effective_theme()
        if key != self.theme_key:
            self.theme_key = key
            self.st.set_theme(THEMES[key])
            winutil.set_title_bar(self.root, THEMES[key].dark)
        self.panel.mark_themes()

    def pick_theme(self, key):
        theme = get_theme(key)
        s = self.settings
        following = s["follow_system"] and winutil.system_prefers_dark() is not None
        s["theme"] = theme.key
        s["dark_theme" if theme.dark else "light_theme"] = theme.key
        self._save_soon()
        self._apply_theme()
        if following:
            self.panel.refresh()  # the hint names the light and dark picks

    def _browse_themes(self, step):
        if not (self.panel_open and self.panel.tab == "theme"):
            return
        keys = list(THEMES)
        i = keys.index(self.theme_key) + step
        if 0 <= i < len(keys):
            self.pick_theme(keys[i])

    def _watch_system(self):
        """Follow Windows when it switches between light and dark."""
        if self.settings["follow_system"]:
            self._apply_theme()
        self._later("system", 2000, self._watch_system)

    # ---- choosing a hotkey ---------------------------------------------
    def capture_key(self, setting):
        if self.clicker.running:
            return
        self.capturing = setting
        self.panel.refresh()

    def cancel_capture(self):
        self.capturing = None

    def cancel_capture_and_refresh(self):
        self.capturing = None
        self.panel.refresh()

    def _captured(self, name):
        setting = self.capturing
        if not setting or name is None:
            return                    # not a usable key: keep waiting
        self.capturing = None
        if name != "esc":             # Esc cancels; it has its own switch
            self.change(setting, name)
        self.panel.refresh()

    # ---- choosing the fixed spot ---------------------------------------
    def pick_spot(self):
        self.picking_left = 3
        self.panel.refresh()
        self._later("pick", 1000, self._pick_tick)

    def _pick_tick(self):
        self.picking_left -= 1
        if self.picking_left > 0:
            self._later("pick", 1000, self._pick_tick)
        else:
            x, y = self.clicker.pointer()
            self.settings["fixed_spot"] = [int(x), int(y)]
            self.change("position_mode", "fixed")
        if self.panel_open:
            self.panel.refresh()

    def cancel_pick(self, refresh=True):
        self._cancel("pick")
        self.picking_left = 0
        if refresh and self.panel_open:
            self.panel.refresh()

    # ---- profiles ------------------------------------------------------
    def describe_values(self, v):
        if v["rate_mode"] == "cps":
            parts = [f"{v['cps']} per second"]
        else:
            parts = [f"every {v['interval_value']} {UNIT_LABELS[v['interval_unit']].lower()}"]
        parts.append(v["button"].lower() + (" double" if v["click_type"] == "double" else ""))
        parts.append("hold key" if v["activation"] == "hold" else f"{v['delay']}s delay")
        if v["position_mode"] == "fixed":
            parts.append("fixed spot")
        return ", ".join(parts)

    def save_profile(self, name):
        """Save the current values under ``name``. Returns a message on failure."""
        name = name.strip()
        profiles = self.settings["profiles"]
        if not name:
            return "Type a name first."
        if name not in profiles and len(profiles) >= config.MAX_PROFILES:
            return f"{config.MAX_PROFILES} profiles is the limit. Delete one first."
        self.rate.commit()
        self.delay.commit()
        profiles[name] = config.clean(self.settings, config.PROFILE_KEYS)
        self._save_soon()
        return None

    def load_profile(self, name):
        values = self.settings["profiles"].get(name)
        if not values or self.clicker.running:
            return
        self.settings.update(config.clean(values, config.PROFILE_KEYS))
        self._setup_rate()
        self.button.set(self.settings["button"])
        self.delay.setup("ARM DELAY", self.settings["delay"], 0, 30, "SEC")
        self._refresh_labels()
        self._sync_keys()
        self._save_soon()
        self.flash(f"> PROFILE LOADED // {name.upper()}")
        self.panel.refresh()

    def delete_profile(self, name):
        self.settings["profiles"].pop(name, None)
        self._save_soon()
        self.panel.refresh()

    # ---- about ---------------------------------------------------------
    def open_updates(self):
        winutil.open_url(UPDATE_URL)

    def open_settings_folder(self):
        winutil.open_folder(config.settings_dir())

    def reset_settings(self):
        fresh = config.clean({})
        fresh["profiles"] = self.settings["profiles"]
        self.settings = fresh
        self._restart()

    # ---- the key listener (runs on its own thread) -----------------------
    def _sync_keys(self):
        s = self.settings
        stop_vks = {key_vk(s["stop_key"])}
        if s["esc_stops"]:
            stop_vks.add(key_vk("esc"))
        self._keys = Keys(start=s["start_key"], stop=s["stop_key"], esc=s["esc_stops"],
                          start_stops=s["start_key_stops"] or s["start_key"] == s["stop_key"],
                          hold=s["activation"] == "hold", block=s["block_stop_key"],
                          stop_vks=frozenset(v for v in stop_vks if v))

    def _on_press(self, key):
        name = key_name(key)
        now = time.monotonic()
        # A held key repeats its press. Treat a press as "still held" unless
        # the key was released or has been quiet for a while (a missed release).
        held = name in self._pressed and now - self._pressed[name] < 1.5
        self._pressed[name] = now
        if self.capturing:
            if not held:
                self.events.put(("capture", name))
            return
        k = self._keys
        if self.clicker.running:
            stops = name == k.stop or (name == "esc" and k.esc)
            toggles = name == k.start and k.start_stops and not k.hold and not held
            if stops or toggles:
                self.clicker.stop()
        elif name == k.start and not held:
            if k.hold:
                self._hold_down = True
            self.events.put(("start", k.hold))

    def _on_release(self, key):
        name = key_name(key)
        self._pressed.pop(name, None)
        k = self._keys
        if k.hold and name == k.start:
            self._hold_down = False
            self.clicker.stop()

    def _win32_filter(self, msg, data):
        """Windows only: called for every key before other programs see it.

        Used for "block the stop key while clicking": the stop key ends the
        run here and is then swallowed until it is released. This must never
        raise, apart from the deliberate suppress_event() at the end.
        """
        swallow = False
        try:
            vk = data.vkCode
            if self._swallow_vk == vk:
                swallow = True
                if msg in (0x0101, 0x0105):          # WM_KEYUP, WM_SYSKEYUP
                    self._swallow_vk = None
            elif (msg in (0x0100, 0x0104)            # WM_KEYDOWN, WM_SYSKEYDOWN
                  and self._keys.block and vk in self._keys.stop_vks
                  and self.clicker.running and not self.capturing):
                self.clicker.stop()
                self._swallow_vk = vk
                swallow = True
        except Exception:
            swallow = False
        if swallow:
            self.listener.suppress_event()
        return True

    def _poll(self):
        """Act on key presses reported by the listener thread."""
        try:
            while True:
                kind, value = self.events.get_nowait()
                if kind == "capture":
                    self._captured(value)
                elif self._typing_a_hotkey():
                    pass                    # a letter typed into one of our boxes
                elif value:                 # start, hold mode
                    if self._hold_down:
                        self.start(from_hold=True)
                else:
                    self.start()
        except queue.Empty:
            pass
        self._later("poll", 15, self._poll)

    def _typing_a_hotkey(self):
        """True if the start key is a letter or number and the user is typing
        in one of this window's boxes, where it should just be typed."""
        if len(self.settings["start_key"]) != 1:
            return False
        try:
            return isinstance(self.root.focus_get(), tk.Entry)
        except (KeyError, tk.TclError):
            return False

    # ---- controls ------------------------------------------------------
    def flash(self, text, seconds=2.5):
        """Show a message on the status line for a moment."""
        self._flash_text, self._flash_until = text, time.perf_counter() + seconds

    def start(self, from_hold=False):
        if self.clicker.running:
            return
        s = self.settings
        hold = s["activation"] == "hold"
        if hold and not from_hold:
            self.flash(f"> HOLD {key_label(s['start_key'])} TO CLICK")
            return
        fixed = s["position_mode"] == "fixed"
        if fixed and not s["fixed_spot"]:
            self.flash("> NO FIXED SPOT SET // SEE SETTINGS")
            return
        self.close_settings()  # show the dial while it runs
        self.rate_samples.clear()
        self._flash_until = 0.0
        # Pick up any value still being typed, and take focus out of the
        # field so keystrokes don't land in it while clicking.
        self.rate.commit()
        self.delay.commit()
        self.root.focus_set()
        self._update_avoid_rect()
        self.clicker.start(Run(
            button=s["button"],
            interval=config.interval_seconds(s),
            delay=0 if hold else s["delay"],
            double=s["click_type"] == "double",
            fixed_spot=s["fixed_spot"] if fixed else None,
            max_clicks=s["max_clicks"] if s["limit_clicks"] else 0,
            max_seconds=s["max_minutes"] * 60 if s["limit_minutes"] else 0,
            corner_stop=s["corner_stop"],
            avoid_window=s["avoid_own_window"],
        ))
        if hold and not self._hold_down:
            self.clicker.stop()   # the key was released while we were starting
        if s["mini_while_clicking"] and not self.mini_on:
            self.set_mini(True)
            self._auto_mini = True

    def stop(self):
        self.clicker.stop()

    # ---- animation loop -------------------------------------------------
    def _tick(self):
        self.frame_no += 1
        now = time.perf_counter()
        c = self.clicker
        state = c.state
        s = self.settings
        t = self.st.theme
        motion = not s["reduce_motion"]
        self._update_avoid_rect()

        # React once when a run starts or ends.
        if state != self._last_state:
            was, self._last_state = self._last_state, state
            if state == "clicking" and s["sounds"]:
                winutil.beep(self.root, "start")
            if state in ("stopped", "cancelled"):
                if was == "clicking" and s["sounds"]:
                    winutil.beep(self.root, "stop")
                if self._auto_mini:
                    self.set_mini(False)

        # Measured clicks per second over the last second.
        self.rate_samples.append((now, c.clicks))
        while self.rate_samples and now - self.rate_samples[0][0] > 1.0:
            self.rate_samples.pop(0)
        rate = 0.0
        if state == "clicking" and len(self.rate_samples) > 1:
            (t0, n0), (t1, n1) = self.rate_samples[0], self.rate_samples[-1]
            rate = (n1 - n0) / max(1e-6, t1 - t0)

        start, stop = key_label(s["start_key"]), key_label(s["stop_key"])
        hold = s["activation"] == "hold"
        if state == "countdown":
            color = t.arm
            text = "> ARMING // MOVE CURSOR TO TARGET"
            if s["position_mode"] == "fixed":
                text = "> ARMING // TARGET IS THE FIXED SPOT"
            short = f"ARMING {max(0.0, c.go_time - now):.1f}"
        elif state == "clicking":
            color = t.fire
            if c.blocked:
                text, short = "> HOLDING // POINTER IS OVER THIS WINDOW", "HOLDING"
            else:
                text = (f"> FIRING // RELEASE {start} TO STOP" if hold
                        else f"> FIRING // PRESS {stop} TO ABORT")
                short = self._pace(c, now, rate)
        elif state == "stopped":
            color = t.done
            text, short = {
                "clicks": ("> CLICK LIMIT REACHED", "CLICK LIMIT"),
                "time": ("> TIME LIMIT REACHED", "TIME LIMIT"),
                "corner": ("> CORNER STOP", "CORNER STOP"),
                "error": ("> STOPPED // CLICKING FAILED", "FAILED"),
            }.get(c.reason, ("> SEQUENCE COMPLETE", "STOPPED"))
            if c.reason != "error":
                text += f" // {c.clicks} CLICKS"
        elif state == "cancelled":
            color = t.muted
            text, short = "> ARMING CANCELLED", "CANCELLED"
        else:
            color = t.accent
            text = (f"> STANDBY // HOLD {start} TO CLICK" if hold
                    else f"> STANDBY // PRESS ENGAGE OR {start}")
            short = "STANDBY"
        if now < self._flash_until and state not in ("countdown", "clicking"):
            text = self._flash_text

        blink = (self.frame_no // 15) % 2 == 0 if motion else True
        cursor = ("▌" if blink else " ") if motion else ""
        self.status.config(text=text + cursor, fg=color)
        self.online.config(fg=t.done if state != "clicking" or (motion and blink) else t.fire)

        if self.mini_on:
            self.mini_dot.config(fg=color)
            self.mini_count.config(text=f"{c.clicks:05d}")
            self.mini_status.config(text=short, fg=color)
        elif not self.panel_open:
            self._draw_reactor(state, color, now, rate, motion)

        busy = state in ("countdown", "clicking")
        self._later("tick", 33 if motion else (100 if busy else 250), self._tick)

    @staticmethod
    def _pace(c, now, rate):
        """What to show for speed: the measured rate, or time to the next click."""
        if c.interval < 1.5:
            return f"{rate:5.1f} CPS"
        left = max(0.0, c.next_click - now)
        if left < 60:
            return f"NEXT {left:4.1f}S"
        return f"NEXT {int(left // 60)}:{int(left % 60):02d}"

    def _draw_reactor(self, state, color, now, rate, motion):
        st, cv, s = self.st, self.reactor, self.SIZE
        theme = st.theme
        bg = theme.bg
        cx = cy = s / 2
        cv.delete("all")
        t = now

        # Faint targeting grid.
        for r in (118, 66, 40):
            cv.create_oval(cx - r, cy - r, cx + r, cy + r, outline=theme.grid, width=st.w(1))
        for x0, y0, x1, y1 in ((-124, 0, -84, 0), (84, 0, 124, 0),
                               (0, -124, 0, -84), (0, 84, 0, 124)):
            cv.create_line(cx + x0, cy + y0, cx + x1, cy + y1, fill=theme.grid, width=st.w(1))

        # Tick ring, with a rotating sweep unless motion is reduced.
        speed = {"clicking": 360, "countdown": 120}.get(state, 40)
        sweep = (t * speed) % 360
        n = 72
        for i in range(n):
            ang = i * 360 / n
            glow = max(0.0, 1 - ((sweep - ang) % 360) / 90) if motion else 0.0
            base = 0.22 if i % 6 else 0.4
            col = mix(bg, color, base + (1 - base) * glow)
            r1 = 100 if i % 6 == 0 else 104
            a = math.radians(ang - 90)
            cv.create_line(cx + r1 * math.cos(a), cy + r1 * math.sin(a),
                           cx + 112 * math.cos(a), cy + 112 * math.sin(a),
                           fill=col, width=st.w(2))

        # Main arc ring.
        r = 90
        box = (cx - r, cy - r, cx + r, cy + r)
        thick = st.w(6)
        cv.create_oval(*box, outline=mix(bg, color, 0.18), width=thick)
        if state == "countdown":
            remaining = max(0.0, self.clicker.go_time - now)
            frac = remaining / self.clicker.delay if self.clicker.delay else 0
            cv.create_arc(*box, start=90, extent=-359.9 * frac, style="arc",
                          outline=color, width=thick)
        elif state == "clicking":
            if motion:
                spin = -(t * 220) % 360
                for k in range(3):
                    cv.create_arc(*box, start=spin + k * 120, extent=70, style="arc",
                                  outline=color, width=thick)
            else:
                cv.create_oval(*box, outline=color, width=thick)
        elif motion:
            breathe = 0.5 + 0.5 * math.sin(t * 2)
            cv.create_arc(*box, start=-(t * 30) % 360, extent=40, style="arc",
                          outline=mix(bg, color, 0.5 + 0.5 * breathe), width=thick)

        # Inner core.
        ri = 74
        pulse = 0.5 + 0.5 * math.sin(t * (14 if state == "clicking" else 3)) if motion else 0.4
        cv.create_oval(cx - ri, cy - ri, cx + ri, cy + ri,
                       fill=mix(bg, color, 0.05 + 0.05 * pulse),
                       outline=mix(bg, color, 0.45), width=st.w(1))

        # Centre readout.
        c = self.clicker
        if state == "countdown":
            big = f"{max(0.0, c.go_time - now):.1f}"
            top, bottom = "T-MINUS", "SECONDS"
        else:
            big = f"{c.clicks:05d}"
            bottom = "CLICKS"
            if state != "clicking":
                top = "TOTAL"
            elif c.blocked:
                top = "HOLDING"
            else:
                top = self._pace(c, now, rate)
        size = 30 if len(big) <= 5 else 24 if len(big) == 6 else 20
        cv.create_text(cx, cy - 32, text=top, fill=color, font=(self.mono, 9, "bold"))
        cv.create_text(cx, cy + 2, text=big,
                       fill=theme.text if state != "clicking" else color,
                       font=(self.mono, size, "bold"))
        cv.create_text(cx, cy + 34, text=bottom, fill=color, font=(self.mono, 9, "bold"))
        st.finish(cv)


def main():
    winutil.enable_sharp_rendering()
    while True:
        root = tk.Tk()
        app = App(root, config.load())
        root.mainloop()
        if not app.restart:
            break


if __name__ == "__main__":
    main()
