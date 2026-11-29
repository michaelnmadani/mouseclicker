"""The app's own widgets, and the Styler that themes and scales them.

Sizes in this file are written for a 100% display. ``Styler.px`` and
``Styler.finish`` multiply them by the display scale, so the drawn parts (the
buttons, the cog, the switches) grow in step with the text.
"""

import math
import tkinter as tk
import tkinter.font as tkfont

from themes import mix


def pick_font(*names):
    available = set(tkfont.families())
    for name in names:
        if name in available:
            return name
    return "TkDefaultFont"


class Styler:
    """Remembers which theme colour each widget uses, so switching theme can
    repaint the whole window in place. Also carries the display scale.

    A colour is given as a role name from themes.Theme ("bg", "accent", ...)
    or as a function of the theme for mixed tints.
    """

    def __init__(self, theme, scale=1.0):
        self.theme = theme
        self.k = scale
        self._rules = []    # (widget, {tk option: role or function})
        self._repaint = []  # (owner widget, redraw callback)

    # ---- scale ---------------------------------------------------------
    def px(self, n):
        """A length in pixels at the current display scale."""
        return int(round(n * self.k)) if n else 0

    def pad(self, a, b):
        return (self.px(a), self.px(b))

    def w(self, n):
        """A line width at the current display scale."""
        return max(1.0, n * self.k)

    def finish(self, canvas):
        """Scale a canvas that was drawn in 100% coordinates."""
        if self.k != 1.0:
            canvas.scale("all", 0, 0, self.k, self.k)

    # ---- colour --------------------------------------------------------
    def color(self, spec):
        return spec(self.theme) if callable(spec) else getattr(self.theme, spec)

    def apply(self, widget, **options):
        self._rules.append((widget, options))
        widget.configure(**{k: self.color(v) for k, v in options.items()})
        return widget

    def on_change(self, owner, callback):
        self._repaint.append((owner, callback))

    def prune(self):
        """Forget widgets that have been destroyed."""
        self._rules = [r for r in self._rules if _alive(r[0])]
        self._repaint = [r for r in self._repaint if _alive(r[0])]

    def set_theme(self, theme):
        self.theme = theme
        self.prune()
        for widget, options in self._rules:
            widget.configure(**{k: self.color(v) for k, v in options.items()})
        for _, callback in self._repaint:
            callback()


def _alive(widget):
    try:
        return bool(widget.winfo_exists())
    except tk.TclError:
        return False


# ---------------------------------------------------------------- buttons ---
class NeonButton(tk.Canvas):
    """Flat button with chamfered corners and a glowing outline."""

    def __init__(self, master, st, text, sub, role, command, width=160, height=58, font=None):
        super().__init__(master, width=st.px(width), height=st.px(height),
                         highlightthickness=0, cursor="hand2")
        self.st, self.role = st, role
        self.text, self.sub, self.command = text, sub, command
        self.w, self.h, self.font = width, height, font
        self.hover = False
        self.bind("<Enter>", lambda e: self._set_hover(True))
        self.bind("<Leave>", lambda e: self._set_hover(False))
        self.bind("<ButtonRelease-1>", lambda e: self.command())
        st.apply(self, bg="panel")
        st.on_change(self, self.draw)
        self.draw()

    def _set_hover(self, value):
        self.hover = value
        self.draw()

    def set_sub(self, sub):
        if sub != self.sub:
            self.sub = sub
            self.draw()

    def draw(self):
        st, t = self.st, self.st.theme
        color = getattr(t, self.role)
        self.delete("all")
        w, h, k = self.w - 2, self.h - 2, 12
        pts = [1 + k, 1, w, 1, w, h - k, w - k, h, 1, h, 1, 1 + k]
        fill = mix(t.panel, color, 0.28 if self.hover else 0.10)
        self.create_polygon(pts, fill=fill, outline=color, width=st.w(2))
        # Corner accent.
        self.create_line(w - 18, h - 4, w - 4, h - 18, fill=color, width=st.w(2))
        label = t.text if self.hover else color
        self.create_text(self.w / 2, self.h / 2 - 7, text=self.text,
                         fill=label, font=(self.font, 14, "bold"))
        self.create_text(self.w / 2, self.h / 2 + 13, text=self.sub,
                         fill=label, font=(self.font, 8))
        st.finish(self)


class IconButton(tk.Canvas):
    """A small round icon button: the settings cog, mini and expand."""

    SIZE = 30

    def __init__(self, master, st, icon, command, bg="bg"):
        super().__init__(master, width=st.px(self.SIZE), height=st.px(self.SIZE),
                         highlightthickness=0, cursor="hand2")
        self.st, self.icon, self.command = st, icon, command
        self.hover = False
        self.active = False
        self.bind("<Enter>", lambda e: self._set_hover(True))
        self.bind("<Leave>", lambda e: self._set_hover(False))
        self.bind("<ButtonRelease-1>", lambda e: self.command())
        st.apply(self, bg=bg)
        st.on_change(self, self.draw)
        self.draw()

    def _set_hover(self, value):
        self.hover = value
        self.draw()

    def set_active(self, value):
        self.active = value
        self.draw()

    def draw(self):
        st, t = self.st, self.st.theme
        s, c = self.SIZE, self.SIZE / 2
        self.delete("all")
        if self.active or self.hover:
            self.create_oval(1, 1, s - 2, s - 2,
                             fill=mix(t.bg, t.accent, 0.28 if self.active else 0.14),
                             outline=t.accent if self.active else "")
        color = t.text if (self.active or self.hover) else t.muted
        if self.icon == "cog":
            for i in range(8):  # teeth
                a = math.radians(i * 45)
                self.create_line(c + 6.5 * math.cos(a), c + 6.5 * math.sin(a),
                                 c + 10.5 * math.cos(a), c + 10.5 * math.sin(a),
                                 fill=color, width=st.w(3))
            self.create_oval(c - 6, c - 6, c + 6, c + 6, outline=color, width=st.w(3))
        elif self.icon == "mini":
            # A window shrinking into its corner.
            self.create_rectangle(c - 8, c - 7, c + 8, c + 7, outline=color, width=st.w(2))
            self.create_rectangle(c, c, c + 8, c + 7, fill=color, outline=color)
        else:  # "expand": a small window growing back
            self.create_rectangle(c - 8, c - 7, c + 8, c + 7, outline=color, width=st.w(2))
            self.create_line(c - 8, c - 5, c + 8, c - 5, fill=color, width=st.w(3))
        st.finish(self)


class TextButton(tk.Label):
    """A small bordered text button for the settings rows."""

    def __init__(self, master, st, text, command, font, role="accent", bg="bg"):
        super().__init__(master, text=text, font=font, cursor="hand2",
                         padx=st.px(8), pady=st.px(3), highlightthickness=st.px(1) or 1)
        self.st, self.role, self.base, self.command = st, role, bg, command
        st.apply(self, bg=self._fill(0.10), fg=role, highlightbackground=role)
        self.bind("<Enter>", lambda e: self.config(
            bg=self._fill(0.28)(st.theme), fg=st.theme.text))
        self.bind("<Leave>", lambda e: self.config(
            bg=self._fill(0.10)(st.theme), fg=getattr(st.theme, self.role)))
        self.bind("<ButtonRelease-1>", lambda e: self.command())

    def _fill(self, amount):
        return lambda t: mix(getattr(t, self.base), getattr(t, self.role), amount)

    def set_role(self, role):
        """Recolour the button (used for the 'click again to confirm' state)."""
        self.role = role
        t = self.st.theme
        self.config(bg=self._fill(0.10)(t), fg=getattr(t, role),
                    highlightbackground=getattr(t, role))
        for i, (widget, _) in enumerate(self.st._rules):
            if widget is self:
                self.st._rules[i] = (self, dict(bg=self._fill(0.10), fg=role,
                                                highlightbackground=role))


class Switch(tk.Canvas):
    """An on/off switch. On is filled; off is hollow with the knob at the left."""

    W, H = 36, 20

    def __init__(self, master, st, value, on_change, bg="bg"):
        super().__init__(master, width=st.px(self.W), height=st.px(self.H),
                         highlightthickness=0, cursor="hand2")
        self.st, self.value, self.on_change = st, bool(value), on_change
        self.bind("<ButtonRelease-1>", lambda e: self.toggle())
        st.apply(self, bg=bg)
        self._bg = bg
        st.on_change(self, self.draw)
        self.draw()

    def toggle(self):
        self.value = not self.value
        self.draw()
        self.on_change(self.value)

    def set(self, value):
        self.value = bool(value)
        self.draw()

    def draw(self):
        st, t = self.st, self.st.theme
        w, h = self.W, self.H
        y, r = h / 2, h / 2 - 2
        self.delete("all")
        back = getattr(t, self._bg)
        if self.value:
            self.create_line(r + 2, y, w - r - 2, y, fill=t.accent,
                             width=st.w(2 * r), capstyle="round")
            self.create_oval(w - 2 * r, y - r + 3, w - 5, y + r - 3, fill=back, outline=back)
        else:
            self.create_line(r + 2, y, w - r - 2, y, fill=t.muted,
                             width=st.w(2 * r), capstyle="round")
            self.create_line(r + 2, y, w - r - 2, y, fill=back,
                             width=st.w(2 * r - 3), capstyle="round")
            self.create_oval(5, y - r + 3, 2 * r, y + r - 3, fill=t.muted, outline=t.muted)
        st.finish(self)


# ---------------------------------------------------------------- inputs ----
class NumberBox(tk.Frame):
    """[ - ] typeable number [ + ], with press-and-hold repeat."""

    def __init__(self, master, st, value, lo, hi, fonts, unit="", on_change=None,
                 bg="panel", size=13):
        super().__init__(master)
        self.st, self._bg = st, bg
        self.value, self.lo, self.hi = value, lo, hi
        self.on_change = on_change
        self._repeat_job = None
        ui, mono = fonts
        st.apply(self, bg=bg)

        self.minus = self._arrow("−", -1, ui, size)
        self.minus.grid(row=0, column=0)

        # Typeable field: [ 20  CPS ] inside one glowing box.
        self.box = tk.Frame(self, highlightthickness=st.px(1) or 1)
        st.apply(self.box, bg="bg", highlightbackground="dim", highlightcolor="accent")
        self.box.grid(row=0, column=1, padx=st.px(4))
        self.text = tk.StringVar()
        vcmd = (self.register(self._typing_ok), "%P")
        self.entry = tk.Entry(self.box, textvariable=self.text, justify="right",
                              width=max(4, len(str(hi)) + 1),
                              relief="flat", bd=0, highlightthickness=0,
                              font=(mono, size, "bold"), validate="key", validatecommand=vcmd)
        st.apply(self.entry, bg="bg", fg="accent", insertbackground="accent",
                 selectbackground=lambda t: mix(t.bg, t.accent, 0.3),
                 selectforeground="text")
        self.entry.pack(side="left", padx=st.pad(6, 2 if unit else 6), ipady=st.px(2))
        self.unit = tk.Label(self.box, text=unit, width=3, anchor="w", font=(mono, 9, "bold"))
        st.apply(self.unit, bg="bg", fg="muted")
        if unit:
            self.unit.pack(side="left", padx=st.pad(0, 6))

        self.plus = self._arrow("+", +1, ui, size)
        self.plus.grid(row=0, column=2)

        top = self.winfo_toplevel
        self.entry.bind("<Return>", lambda e: (self.commit(), top().focus_set()))
        self.entry.bind("<KP_Enter>", lambda e: (self.commit(), top().focus_set()))
        self.entry.bind("<FocusOut>", lambda e: self.commit())
        self.entry.bind("<FocusIn>", lambda e: self.entry.select_range(0, "end"))
        self.entry.bind("<Up>", lambda e: (self.step(1), "break")[1])
        self.entry.bind("<Down>", lambda e: (self.step(-1), "break")[1])
        for w in (self.entry, self.box, self.unit):
            w.bind("<MouseWheel>", lambda e: self.step(1 if e.delta > 0 else -1))
            w.bind("<Button-4>", lambda e: self.step(1))
            w.bind("<Button-5>", lambda e: self.step(-1))
        self.render()

    def _typing_ok(self, proposed):
        return proposed == "" or (proposed.isdigit() and len(proposed) <= len(str(self.hi)))

    def _arrow(self, text, direction, ui, size):
        st = self.st
        b = tk.Label(self, text=text, font=(ui, size, "bold"), width=2,
                     cursor="hand2", highlightthickness=st.px(1) or 1)
        st.apply(b, bg=self._bg, fg="accent", highlightbackground="dim")
        b.bind("<ButtonPress-1>", lambda e: self._press(direction))
        b.bind("<ButtonRelease-1>", lambda e: self._release())
        b.bind("<Enter>", lambda e: b.config(
            bg=mix(getattr(st.theme, self._bg), st.theme.accent, 0.18)))
        b.bind("<Leave>", lambda e: (b.config(bg=getattr(st.theme, self._bg)), self._release()))
        return b

    def _press(self, direction, delay=400):
        self.step(direction)
        self._repeat_job = self.after(delay, self._press, direction, 60)

    def _release(self):
        if self._repeat_job:
            self.after_cancel(self._repeat_job)
            self._repeat_job = None

    def _set(self, value):
        value = max(self.lo, min(self.hi, value))
        changed = value != self.value
        self.value = value
        self.render()
        if changed and self.on_change:
            self.on_change(value)

    def commit(self):
        """Apply whatever was typed, clamped to the allowed range."""
        typed = self.text.get().strip()
        self._set(int(typed) if typed.isdigit() else self.value)
        return self.value

    def step(self, direction):
        self.commit()
        self._set(self.value + direction)

    def setup(self, value, lo, hi, unit=None):
        """Change the range (and unit) without firing on_change."""
        self.lo, self.hi = lo, hi
        self.value = max(lo, min(hi, value))
        if unit is not None:
            self.unit.config(text=unit)
        self.render()

    def render(self):
        self.text.set(str(self.value))


class Stepper(tk.Frame):
    """A labelled NumberBox for the main parameters panel."""

    def __init__(self, master, st, label, value, lo, hi, unit, fonts, on_change=None):
        super().__init__(master)
        ui, _ = fonts
        st.apply(self, bg="panel")
        self.label = tk.Label(self, text=label, font=(ui, 9, "bold"), anchor="w", width=16)
        st.apply(self.label, bg="panel", fg="muted").grid(row=0, column=0, sticky="w")
        self.box = NumberBox(self, st, value, lo, hi, fonts, unit=unit, on_change=on_change)
        self.box.grid(row=0, column=1)

    @property
    def value(self):
        return self.box.value

    def commit(self):
        return self.box.commit()

    def step(self, direction):
        self.box.step(direction)

    def setup(self, label, value, lo, hi, unit):
        self.label.config(text=label)
        self.box.setup(value, lo, hi, unit)


class Choice(tk.Frame):
    """A row of mutually exclusive cells. ``options`` is [(value, label), ...]."""

    def __init__(self, master, st, options, value, on_change, font, bg="panel", width=None):
        super().__init__(master)
        self.st, self._bg = st, bg
        self.value, self.on_change = value, on_change
        self.cells = {}
        st.apply(self, bg=bg)
        for i, (opt, label) in enumerate(options):
            cell = tk.Label(self, text=label, font=font, cursor="hand2",
                            highlightthickness=st.px(1) or 1, pady=st.px(3),
                            padx=st.px(6))
            if width:
                cell.config(width=width, padx=0)
            cell.grid(row=0, column=i, padx=st.pad(0 if i == 0 else 3, 0))
            cell.bind("<Button-1>", lambda e, o=opt: self.pick(o))
            self.cells[opt] = cell
        st.on_change(self, self.paint)
        self.paint()

    def pick(self, opt):
        if opt != self.value:
            self.value = opt
            self.paint()
            if self.on_change:
                self.on_change(opt)

    def set(self, opt):
        self.value = opt
        self.paint()

    def paint(self):
        t = self.st.theme
        for opt, cell in self.cells.items():
            on = opt == self.value
            cell.config(bg=mix(t.panel, t.accent, 0.25) if on else t.bg,
                        fg=t.text if on else t.muted,
                        highlightbackground=t.accent if on else t.dim)


class Segmented(tk.Frame):
    """A labelled Choice for the main parameters panel."""

    def __init__(self, master, st, label, options, value, fonts, on_change=None):
        super().__init__(master)
        ui, mono = fonts
        st.apply(self, bg="panel")
        name = tk.Label(self, text=label, font=(ui, 9, "bold"), anchor="w", width=16)
        st.apply(name, bg="panel", fg="muted").grid(row=0, column=0, sticky="w")
        self.choice = Choice(self, st, [(o, o) for o in options], value, on_change,
                             (mono, 9, "bold"), width=6)
        self.choice.grid(row=0, column=1)

    @property
    def value(self):
        return self.choice.value

    def set(self, value):
        self.choice.set(value)


class ThemeTile(tk.Canvas):
    """One theme in the picker, drawn in that theme's own colours."""

    HEIGHT = 30

    def __init__(self, master, st, theme, font, on_pick, on_hover):
        super().__init__(master, width=st.px(120), height=st.px(self.HEIGHT),
                         bg=theme.bg, highlightthickness=0, cursor="hand2")
        self.st, self.theme, self.font = st, theme, font
        self.mark = ""       # "" | "on" (in use) | "other" (the pick for the other mode)
        self.hover = False
        self.bind("<Configure>", lambda e: self.draw())
        self.bind("<Button-1>", lambda e: on_pick(theme.key))
        self.bind("<Enter>", lambda e: (self._set_hover(True), on_hover(theme)))
        self.bind("<Leave>", lambda e: (self._set_hover(False), on_hover(None)))

    def _set_hover(self, value):
        self.hover = value
        self.draw()

    def set_mark(self, mark):
        if mark != self.mark:
            self.mark = mark
            self.draw()

    def draw(self):
        st, t = self.st, self.theme
        w, h = max(self.winfo_width() / st.k, 60), self.HEIGHT
        self.delete("all")
        if self.mark == "on":
            self.create_rectangle(1, 1, w - 2, h - 2, outline=t.accent, width=st.w(2))
        elif self.mark == "other":
            self.create_rectangle(1, 1, w - 2, h - 2, outline=t.accent, dash=(3, 3))
        else:
            self.create_rectangle(0, 0, w - 1, h - 1,
                                  outline=t.muted if self.hover else t.dim)
        x = w - 10
        for color in (t.done, t.fire, t.arm, t.accent):  # drawn right to left
            self.create_rectangle(x - 6, h / 2 - 6, x, h / 2 + 6, fill=color, outline="")
            x -= 8
        # Use a smaller font if the name would run into the swatches.
        name, room = t.name.upper(), (x - 4 - 10) * st.k
        size = 9 if tkfont.Font(family=self.font, size=9, weight="bold").measure(name) <= room else 8
        self.create_text(10, h / 2, text=name, anchor="w",
                         fill=t.text, font=(self.font, size, "bold"))
        st.finish(self)
