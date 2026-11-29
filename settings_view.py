"""The Settings view: a tabbed panel laid over the main window.

It only draws controls and reports changes. All the behaviour lives in the App
(mouseclicker.py), which it reaches through ``app.change(key, value)`` and a
few named actions.
"""

import tkinter as tk

import config
from themes import THEMES, mix
from version import VERSION
from widgets import Choice, IconButton, NumberBox, Switch, TextButton, ThemeTile
from winutil import WINDOWS

TABS = [("theme", "THEME"), ("clicking", "CLICKING"), ("keys", "KEYS"),
        ("safety", "SAFETY"), ("window", "WINDOW"), ("profiles", "PROFILES"),
        ("about", "ABOUT")]


class SettingsPanel(tk.Frame):
    def __init__(self, root, app, st, fonts):
        super().__init__(root, padx=st.px(14), pady=st.px(12))
        self.app, self.st, self.fonts = app, st, fonts
        self.ui, self.mono = fonts
        self.tab = "theme"
        self.tiles = {}
        self.message = ""        # one-off note shown on the profiles tab
        self._confirm_reset = False
        st.apply(self, bg="bg")

        head = st.apply(tk.Frame(self), bg="bg")
        head.pack(fill="x")
        title = tk.Label(head, text="◢ SETTINGS", font=(self.ui, 16, "bold"))
        st.apply(title, bg="bg", fg="accent").pack(side="left")
        close = tk.Label(head, text="✕", font=(self.ui, 14, "bold"), cursor="hand2",
                         padx=st.px(4))
        st.apply(close, bg="bg", fg="muted").pack(side="right")
        close.bind("<Button-1>", lambda e: app.close_settings())
        close.bind("<Enter>", lambda e: close.config(fg=st.theme.text))
        close.bind("<Leave>", lambda e: close.config(fg=st.theme.muted))
        st.apply(tk.Frame(self, height=st.px(1) or 1), bg="dim").pack(
            fill="x", pady=st.pad(6, 6))

        # Tabs -------------------------------------------------------------
        bar = st.apply(tk.Frame(self), bg="bg")
        bar.pack(fill="x")
        self.tab_labels = {}
        for i, (key, text) in enumerate(TABS):
            cell = st.apply(tk.Frame(bar), bg="bg")
            cell.pack(side="left", padx=st.pad(0 if i == 0 else 9, 0))
            label = tk.Label(cell, text=text, font=(self.mono, 8, "bold"), cursor="hand2")
            label.pack()
            line = tk.Frame(cell, height=st.px(2) or 2)
            line.pack(fill="x", pady=st.pad(2, 0))
            label.bind("<Button-1>", lambda e, k=key: self.switch_tab(k))
            self.tab_labels[key] = (label, line)
        st.on_change(self, self._paint_tabs)

        # Footer (packed before the body so it keeps the bottom edge) --------
        foot = st.apply(tk.Frame(self), bg="bg")
        foot.pack(fill="x", side="bottom")
        hint = tk.Label(foot, text="CHANGES ARE SAVED AUTOMATICALLY\nESC CLOSES",
                        font=(self.mono, 7), justify="left")
        st.apply(hint, bg="bg", fg="muted").pack(side="left")
        self.cog = IconButton(foot, st, "cog", app.close_settings)
        self.cog.set_active(True)
        self.cog.pack(side="right")

        self.body = None
        self.show_tab("theme")

    # ---- tabs ----------------------------------------------------------
    def _paint_tabs(self):
        t = self.st.theme
        for key, (label, line) in self.tab_labels.items():
            on = key == self.tab
            label.config(bg=t.bg, fg=t.accent if on else t.muted)
            line.config(bg=t.accent if on else t.bg)

    def switch_tab(self, key):
        """The user clicked a tab: drop anything half-done, then show it."""
        self.app.cancel_capture()
        self.app.cancel_pick(refresh=False)
        self.show_tab(key)

    def show_tab(self, key):
        """Build (or rebuild) a tab from the current settings."""
        self.tab = key
        self._paint_tabs()
        if self.body is not None:
            self.body.destroy()
            self.st.prune()
        self.tiles = {}
        self.body = self.st.apply(tk.Frame(self), bg="bg")
        self.body.pack(fill="both", expand=True, pady=self.st.pad(10, 0))
        getattr(self, "_tab_" + key)()

    def refresh(self):
        self.show_tab(self.tab)

    # ---- row helpers ---------------------------------------------------
    def _row(self, label, hint=None, parent=None):
        """A settings row: name (and hint) on the left; controls go on the right."""
        st = self.st
        row = st.apply(tk.Frame(parent or self.body), bg="bg")
        row.pack(fill="x", pady=st.px(6))
        left = st.apply(tk.Frame(row), bg="bg")
        left.pack(side="left", fill="x", expand=True)
        name = tk.Label(left, text=label, font=(self.ui, 9, "bold"), anchor="w")
        st.apply(name, bg="bg", fg="text").pack(fill="x")
        if hint:
            self._hint(left, hint)
        return row

    def _hint(self, parent, text, role="muted"):
        st = self.st
        note = tk.Label(parent, text=text, font=(self.ui, 8), anchor="w", justify="left",
                        wraplength=st.px(190))
        st.apply(note, bg="bg", fg=role).pack(fill="x")
        parent.bind("<Configure>",
                    lambda e: note.config(wraplength=max(st.px(60), e.width - st.px(6))))
        return note

    def _switch(self, row, key):
        Switch(row, self.st, self.app.settings[key],
               lambda v: self.app.change(key, v)).pack(side="right")

    def _choice(self, row, key, options):
        Choice(row, self.st, options, self.app.settings[key],
               lambda v: self.app.change(key, v), (self.mono, 8, "bold"),
               bg="bg").pack(side="right")

    def _number(self, row, key):
        lo, hi = config.RANGES[key]
        NumberBox(row, self.st, self.app.settings[key], lo, hi, self.fonts,
                  on_change=lambda v: self.app.change(key, v), bg="bg",
                  size=10).pack(side="right", padx=self.st.pad(0, 8))

    def _button(self, row, text, command, role="accent"):
        button = TextButton(row, self.st, text, command, (self.mono, 8, "bold"), role=role)
        button.pack(side="right")
        return button

    # ---- THEME ---------------------------------------------------------
    def _tab_theme(self):
        st, s = self.st, self.app.settings
        grid = st.apply(tk.Frame(self.body), bg="bg")
        grid.pack(fill="x")
        grid.columnconfigure((0, 1), weight=1, uniform="tiles")
        for i, theme in enumerate(THEMES.values()):
            tile = ThemeTile(grid, st, theme, self.ui, self.app.pick_theme, self._describe)
            tile.grid(row=i // 2, column=i % 2, sticky="ew", pady=st.px(2),
                      padx=st.pad(0, 3) if i % 2 == 0 else st.pad(3, 0))
            self.tiles[theme.key] = tile

        # Description of the theme under the pointer (or the one in use).
        # Two lines high so the layout doesn't jump when the text wraps.
        self.note = tk.Label(self.body, font=(self.ui, 9), anchor="nw", justify="left", height=2)
        st.apply(self.note, bg="bg", fg="muted").pack(fill="x", pady=st.pad(6, 0))
        self.note.bind("<Configure>", lambda e: self.note.config(wraplength=e.width))

        if not WINDOWS:
            hint = "Works on Windows only."
        elif s["follow_system"]:
            hint = (f"Light: {THEMES[s['light_theme']].name}. Dark: {THEMES[s['dark_theme']].name}. "
                    "Pick a tile to change either.")
        else:
            hint = "Switches between a light and a dark theme when Windows does."
        self._switch(self._row("FOLLOW WINDOWS LIGHT / DARK", hint), "follow_system")
        self.mark_themes()

    def _describe(self, theme):
        theme = theme or THEMES[self.app.theme_key]
        self.note.config(text=f"{theme.name}: {theme.note}")

    def mark_themes(self):
        """Outline the theme in use (and, when following Windows, the other pick)."""
        if not self.tiles:
            return
        s = self.app.settings
        other = None
        if s["follow_system"] and WINDOWS:
            other = s["light_theme"] if self.st.theme.dark else s["dark_theme"]
        for key, tile in self.tiles.items():
            tile.set_mark("on" if key == self.app.theme_key else "other" if key == other else "")
        self._describe(None)

    # ---- CLICKING ------------------------------------------------------
    def _tab_clicking(self):
        s = self.app.settings
        self._choice(self._row("CLICK TYPE"), "click_type",
                     [("single", "SINGLE"), ("double", "DOUBLE")])
        self._choice(self._row("SET SPEED AS", "Interval allows slow clicking, such as "
                                               "once every 5 minutes."),
                     "rate_mode", [("cps", "PER SECOND"), ("interval", "INTERVAL")])
        self._choice(self._row("INTERVAL UNIT", "Used when speed is set as an interval."),
                     "interval_unit", [("ms", "MS"), ("s", "SEC"), ("min", "MIN")])
        self._choice(self._row("CLICK AT"), "position_mode",
                     [("cursor", "POINTER"), ("fixed", "FIXED SPOT")])

        spot = s["fixed_spot"]
        picking = self.app.picking_left
        if picking:
            hint = f"Move the pointer to the spot. Capturing in {picking}..."
        elif spot:
            hint = f"X {spot[0]}, Y {spot[1]}. The pointer jumps there to click, then returns."
        else:
            hint = "Not set yet. Press PICK, then move the pointer to the spot within 3 seconds."
        self._button(self._row("FIXED SPOT", hint), "CANCEL" if picking else "PICK SPOT",
                     self.app.cancel_pick if picking else self.app.pick_spot,
                     role="arm" if picking else "accent")

        self._choice(self._row("START AND STOP", "Hold: clicks only while the start key is "
                                                 "held down, with no countdown."),
                     "activation", [("toggle", "TOGGLE"), ("hold", "HOLD KEY")])
        self._switch(self._row("REMEMBER MY VALUES", "Keeps the rate, button and delay "
                                                     "for next time."), "remember_values")

    # ---- KEYS ----------------------------------------------------------
    def _key_row(self, label, key, hint=None):
        st, app = self.st, self.app
        capturing = app.capturing == key
        row = self._row(label, hint)
        self._button(row, "CANCEL" if capturing else "CHANGE",
                     app.cancel_capture_and_refresh if capturing else (lambda: app.capture_key(key)),
                     role="arm" if capturing else "accent")
        cap = tk.Label(row, text="PRESS A KEY" if capturing else app.key_label(app.settings[key]),
                       font=(self.mono, 10, "bold"), padx=st.px(8), pady=st.px(2),
                       highlightthickness=st.px(1) or 1)
        st.apply(cap, bg="panel", fg="arm" if capturing else "text",
                 highlightbackground="arm" if capturing else "dim")
        cap.pack(side="right", padx=st.pad(0, 8))

    def _tab_keys(self):
        self._key_row("START KEY", "start_key")
        self._key_row("STOP KEY", "stop_key")
        self._switch(self._row("ESC ALSO STOPS"), "esc_stops")
        self._switch(self._row("START KEY ALSO STOPS", "One key starts and stops."),
                     "start_key_stops")
        self._switch(self._row("BLOCK THE STOP KEY WHILE CLICKING",
                               "Keeps the key from reaching the program in front, so Space "
                               "doesn't type a space. Windows only."), "block_stop_key")
        self._hint(self.body, "Keys you can use: letters, numbers, function keys, and named "
                              "keys such as Space, Pause or Insert. Esc cancels choosing.")

    # ---- SAFETY --------------------------------------------------------
    def _tab_safety(self):
        row = self._row("STOP AFTER CLICKS")
        self._switch(row, "limit_clicks")
        self._number(row, "max_clicks")
        row = self._row("STOP AFTER MINUTES", "On by default, so a forgotten run ends by itself.")
        self._switch(row, "limit_minutes")
        self._number(row, "max_minutes")
        self._switch(self._row("CORNER STOP", "Pushing the pointer into the top-left corner "
                                              "of the main screen stops the run."), "corner_stop")
        self._switch(self._row("DON'T CLICK ON THIS WINDOW", "Holds fire while the pointer "
                                                             "is over Mouse Clicker."),
                     "avoid_own_window")

    # ---- WINDOW --------------------------------------------------------
    def _tab_window(self):
        self._switch(self._row("ALWAYS ON TOP"), "always_on_top")
        self._switch(self._row("REDUCE MOTION", "Stops the dial animation. The numbers "
                                                "still update."), "reduce_motion")
        self._switch(self._row("MINI WINDOW WHILE CLICKING", "Shrinks to a small bar during "
                                                             "a run, then comes back."),
                     "mini_while_clicking")
        self._switch(self._row("SOUND ON START AND STOP"), "sounds")
        self._choice(self._row("DISPLAY SCALE", "Auto follows Windows. Changing it reopens "
                                                "the window."), "scale",
                     [("auto", "AUTO"), (100, "100"), (125, "125"), (150, "150"), (200, "200")])

    # ---- PROFILES ------------------------------------------------------
    def _tab_profiles(self):
        st, app = self.st, self.app
        top = st.apply(tk.Frame(self.body), bg="bg")
        top.pack(fill="x", pady=st.px(6))
        box = tk.Frame(top, highlightthickness=st.px(1) or 1)
        st.apply(box, bg="bg", highlightbackground="dim", highlightcolor="accent")
        box.pack(side="left")
        self.profile_name = tk.StringVar()
        limit = config.MAX_PROFILE_NAME
        vcmd = (self.register(lambda p: len(p) <= limit), "%P")
        entry = tk.Entry(box, textvariable=self.profile_name, width=limit + 1,
                         relief="flat", bd=0, highlightthickness=0, font=(self.ui, 10),
                         validate="key", validatecommand=vcmd)
        st.apply(entry, bg="bg", fg="text", insertbackground="accent",
                 selectbackground=lambda t: mix(t.bg, t.accent, 0.3), selectforeground="text")
        entry.pack(padx=st.px(6), pady=st.px(4))
        entry.bind("<Return>", lambda e: self._save_profile())
        self._button(top, "SAVE CURRENT", self._save_profile)
        self._hint(self.body, self.message or "Type a name to save the rate, button, delay "
                   "and clicking options. Using an existing name replaces it.",
                   role="arm" if self.message else "muted")
        self.message = ""

        profiles = app.settings["profiles"]
        if not profiles:
            self._hint(self.body, "No profiles yet.")
        for name, values in profiles.items():
            row = self._row(name, app.describe_values(values))
            self._button(row, "✕", lambda n=name: app.delete_profile(n), role="fire")
            load = self._button(row, "LOAD", lambda n=name: app.load_profile(n))
            load.pack_configure(padx=st.pad(0, 6))

    def _save_profile(self):
        self.message = self.app.save_profile(self.profile_name.get()) or ""
        self.refresh()

    # ---- ABOUT ---------------------------------------------------------
    def _tab_about(self):
        st, app = self.st, self.app
        name = tk.Label(self.body, text="MOUSE CLICKER", font=(self.ui, 14, "bold"), anchor="w")
        st.apply(name, bg="bg", fg="text").pack(fill="x", pady=st.pad(4, 0))
        version = tk.Label(self.body, text=f"Version {VERSION}", font=(self.mono, 9), anchor="w")
        st.apply(version, bg="bg", fg="muted").pack(fill="x", pady=st.pad(0, 8))

        self._button(self._row("UPDATES", "Opens the download page. Run the installer "
                                          "again to get the newest version."),
                     "OPEN PAGE", app.open_updates)
        self._button(self._row("SETTINGS FILE", config.settings_path()),
                     "OPEN FOLDER", app.open_settings_folder)
        if self._confirm_reset:
            self._button(self._row("RESET ALL SETTINGS", "This can't be undone. Profiles "
                                                         "are kept."),
                         "CLICK AGAIN TO CONFIRM", app.reset_settings, role="fire")
        else:
            self._button(self._row("RESET ALL SETTINGS", "Back to how it was when first "
                                                         "installed. Profiles are kept."),
                         "RESET", self._ask_reset, role="fire")
        self._confirm_reset = False

    def _ask_reset(self):
        self._confirm_reset = True
        self.refresh()
