"""Settings: defaults, validation, loading and saving.

Everything the user can change lives in one small JSON file. Anything missing
or invalid in that file quietly falls back to its default, so a damaged or
hand-edited file can never stop the app from starting.
"""

import json
import os
import sys

from themes import DEFAULT_THEME, THEMES

APP_NAME = "MouseClicker"

DEFAULTS = {
    # Theme
    "theme": DEFAULT_THEME,
    "follow_system": False,      # follow Windows' light/dark mode
    "light_theme": "daylight",   # used when Windows is in light mode
    "dark_theme": DEFAULT_THEME,  # used when Windows is in dark mode
    # Window
    "always_on_top": True,
    "reduce_motion": False,
    "mini_while_clicking": False,
    "sounds": False,
    "scale": "auto",             # "auto" or a percentage
    # Clicking
    "remember_values": True,
    "cps": 20,
    "interval_value": 5,
    "button": "LEFT",
    "delay": 3,
    "rate_mode": "cps",          # "cps" (clicks per second) or "interval"
    "interval_unit": "s",        # "ms", "s" or "min"
    "click_type": "single",      # "single" or "double"
    "position_mode": "cursor",   # "cursor" or "fixed"
    "fixed_spot": None,          # [x, y] screen position
    "activation": "toggle",      # "toggle" or "hold"
    # Hotkeys
    "start_key": "f6",
    "stop_key": "space",
    "esc_stops": True,
    "start_key_stops": False,
    "block_stop_key": False,
    # Safety
    "limit_clicks": False,
    "max_clicks": 1000,
    "limit_minutes": True,
    "max_minutes": 10,
    "corner_stop": True,
    "avoid_own_window": True,
    # Profiles: name -> saved clicking values
    "profiles": {},
}

CHOICES = {
    "rate_mode": ("cps", "interval"),
    "interval_unit": ("ms", "s", "min"),
    "click_type": ("single", "double"),
    "position_mode": ("cursor", "fixed"),
    "activation": ("toggle", "hold"),
    "button": ("LEFT", "MID", "RIGHT"),
    "scale": ("auto", 100, 125, 150, 200),
}

RANGES = {
    "cps": (1, 200),
    "delay": (0, 30),
    "interval_value": (1, 9999),
    "max_clicks": (1, 99999),
    "max_minutes": (1, 999),
}

# Allowed interval per unit, and seconds per unit.
INTERVAL_RANGES = {"ms": (5, 9999), "s": (1, 3600), "min": (1, 600)}
UNIT_SECONDS = {"ms": 0.001, "s": 1.0, "min": 60.0}

# What "Remember my values" covers, and what a profile stores.
VALUE_KEYS = ("cps", "interval_value", "button", "delay")
PROFILE_KEYS = VALUE_KEYS + ("rate_mode", "interval_unit", "click_type",
                             "position_mode", "fixed_spot", "activation")

MAX_PROFILES = 6
MAX_PROFILE_NAME = 16


def _valid(key, value):
    """Is ``value`` acceptable for setting ``key``?"""
    default = DEFAULTS[key]
    if key in CHOICES:
        return any(value == c and type(value) is type(c) for c in CHOICES[key])
    if key in RANGES:
        lo, hi = RANGES[key]
        return type(value) is int and lo <= value <= hi
    if key in ("theme", "light_theme", "dark_theme"):
        return value in THEMES
    if key in ("start_key", "stop_key"):
        return isinstance(value, str) and 0 < len(value) <= 20
    if key == "fixed_spot":
        return value is None or (
            isinstance(value, list) and len(value) == 2
            and all(type(v) is int and abs(v) < 100000 for v in value))
    if key == "profiles":
        return isinstance(value, dict)
    return type(value) is type(default)  # the on/off settings


def clean(data, keys=None):
    """Return a full settings dict built from ``data`` with bad values dropped."""
    keys = keys or DEFAULTS.keys()
    out = {}
    for key in keys:
        value = data.get(key) if isinstance(data, dict) else None
        out[key] = value if (isinstance(data, dict) and key in data and _valid(key, value)) \
            else _copy(DEFAULTS[key])
    if "profiles" in out:
        profiles = {}
        for name, values in list(out["profiles"].items())[:MAX_PROFILES]:
            if isinstance(name, str) and 0 < len(name) <= MAX_PROFILE_NAME and isinstance(values, dict):
                profiles[name] = clean(values, PROFILE_KEYS)
        out["profiles"] = profiles
    if "interval_value" in out and "interval_unit" in out:
        out["interval_value"] = clamp_interval(out["interval_value"], out["interval_unit"])
    return out


def _copy(value):
    return json.loads(json.dumps(value))


def clamp_interval(value, unit):
    lo, hi = INTERVAL_RANGES[unit]
    return max(lo, min(hi, value))


def interval_seconds(settings):
    """Seconds between clicks for the current rate settings."""
    if settings["rate_mode"] == "cps":
        return 1.0 / settings["cps"]
    return settings["interval_value"] * UNIT_SECONDS[settings["interval_unit"]]


def settings_dir():
    """The per-user settings folder, in the usual place for each system."""
    if sys.platform == "win32":
        base = os.environ.get("APPDATA") or os.path.expanduser("~")
    elif sys.platform == "darwin":
        base = os.path.expanduser("~/Library/Application Support")
    else:
        base = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    return os.path.join(base, APP_NAME)


def settings_path():
    return os.path.join(settings_dir(), "settings.json")


def load():
    """Read saved settings. A missing or damaged file just means defaults."""
    try:
        with open(settings_path(), encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        data = {}
    settings = clean(data)
    if not settings["remember_values"]:
        for key in VALUE_KEYS:
            settings[key] = _copy(DEFAULTS[key])
    return settings


def save(settings):
    """Write settings. Failing to save (read-only disk) must not stop the app."""
    path = settings_path()
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(settings, f, indent=2)
        os.replace(tmp, path)
    except OSError:
        pass
