"""Colour themes for Mouse Clicker.

Each theme is ten colours plus a light/dark flag. Everything else the app
draws (hover tints, faded rings, selection colours) is mixed from these, so a
new theme only needs the ten values below. Run ``python tools/check_themes.py``
after adding or changing one: it checks that text stays readable.

Roles
-----
bg      window background (also the inside of the number boxes)
panel   the parameters panel
grid    faint targeting lines behind the dial
dim     borders and dividers
text    main text
muted   labels and hints
accent  standby colour, controls, ENGAGE
arm     countdown colour
fire    clicking colour, ABORT
done    finished colour, the ONLINE light
"""

from collections import namedtuple

Theme = namedtuple(
    "Theme",
    "key name dark note bg panel grid dim text muted accent arm fire done",
)

DEFAULT_THEME = "reactor"

_THEMES = [
    # ---- dark ------------------------------------------------------------
    Theme("reactor", "Reactor", True, "The original: deep navy with neon cyan.",
          "#070b14", "#0c1322", "#13213a", "#1d3550", "#cfe8ff", "#6f8cab",
          "#00e5ff", "#ffb000", "#ff2e88", "#3dff9a"),
    Theme("synthwave", "Synthwave", True, "Night-drive purple with hot pink and cyan.",
          "#0f0a26", "#170f38", "#261a57", "#3d2b85", "#f6e9ff", "#9b88c9",
          "#ff4fd8", "#ffe14d", "#ff7a3d", "#2de2e6"),
    Theme("matrix", "Matrix", True, "Green phosphor on black.",
          "#020a04", "#06140a", "#0c2412", "#17451f", "#c8ffd4", "#5aa56d",
          "#2bff7a", "#d7ff3f", "#ff6b5e", "#35d6ff"),
    Theme("amber", "Amber CRT", True, "A warm amber terminal.",
          "#0d0700", "#171003", "#2a1c05", "#4f370a", "#ffe2a8", "#b08d47",
          "#ffb000", "#fff07a", "#ff6a3d", "#b9e86b"),
    Theme("arctic", "Arctic", True, "Soft frost blues, easy on the eyes.",
          "#0d141c", "#141e29", "#1f2e3d", "#30475b", "#e6f1f8", "#86a2b7",
          "#88c9f2", "#f2cf7a", "#f58ca0", "#9fdcb4"),
    Theme("deepspace", "Deep Space", True, "Near-black with violet starlight.",
          "#07060f", "#0e0c1c", "#1a1733", "#2f2a5c", "#e4e1ff", "#8c88c2",
          "#9d8cff", "#ffc857", "#ff5fa2", "#5ee6c5"),
    Theme("redalert", "Red Alert", True, "Battle stations.",
          "#120406", "#1c080b", "#331015", "#5c1c25", "#ffe3e3", "#bd858a",
          "#ff5a5a", "#ffa033", "#fff07a", "#7dd87d"),
    Theme("vaporwave", "Vaporwave", True, "Pastel teal and pink on plum.",
          "#24123a", "#2e1949", "#422663", "#5e3a8c", "#fdf0ff", "#b3a0d9",
          "#6ef3e0", "#ffe98a", "#ff8ad8", "#b4f8a0"),
    Theme("stealth", "Stealth", True, "Graphite and grey, almost no colour.",
          "#0b0c0e", "#131518", "#1d2024", "#30343a", "#e8eaed", "#8c919a",
          "#d0d4da", "#e0b050", "#ff7043", "#9ccc65"),
    Theme("blueprint", "Blueprint", True, "White ink on drafting blue.",
          "#0f3a6b", "#124275", "#1c5596", "#3f7abd", "#f2f8ff", "#b3d0ef",
          "#8fe0ff", "#ffe08a", "#ffb3c7", "#a8f0c0"),
    Theme("toxic", "Toxic", True, "Acid green with a purple warning.",
          "#0a0d05", "#121708", "#1f280d", "#384a17", "#f0ffd6", "#93a961",
          "#b6ff1a", "#ffe600", "#cf7dff", "#1affc6"),
    Theme("aurora", "Aurora", True, "Northern lights over dark teal.",
          "#061413", "#0a1f1d", "#123330", "#1e5650", "#dffaf5", "#76aaa3",
          "#3df5c8", "#f5d76e", "#cf9bff", "#7dd3fc"),
    Theme("solar", "Solar Flare", True, "Ember orange on charred brown.",
          "#140a05", "#1f1109", "#361e0f", "#61361a", "#fff0e0", "#bb9575",
          "#ff8a1f", "#ffd84d", "#ff5c7c", "#8ee07a"),
    Theme("sakura", "Sakura", True, "Cherry blossom on dark plum.",
          "#170d14", "#22131d", "#381f30", "#633654", "#ffeaf4", "#bb90a8",
          "#ff9ecb", "#ffd9a0", "#ff5c8a", "#a8e6b0"),
    Theme("royal", "Royal Gold", True, "Gold leaf on midnight.",
          "#0a0a12", "#11111d", "#1e1e33", "#37375f", "#f5f0e0", "#9d97ab",
          "#f0c75e", "#b9a0ff", "#ff5a7a", "#6fd6a8"),
    # ---- light -----------------------------------------------------------
    Theme("daylight", "Daylight", False, "A clean light theme for bright rooms.",
          "#f1f4f8", "#ffffff", "#dde4ec", "#bfc9d6", "#17212e", "#56667a",
          "#005cc2", "#9a5200", "#c00f56", "#0a7339"),
    Theme("icestation", "Ice Station", False, "Cool white and glacier teal.",
          "#e6f0f6", "#f6fafc", "#cddfe9", "#a3c0d1", "#0f2a3a", "#486677",
          "#00647d", "#8f5400", "#b8155a", "#176f43"),
    Theme("retrolcd", "Retro LCD", False, "Olive handheld screen, dark ink.",
          "#c5cf9f", "#d0d9ad", "#b3be8c", "#8c9965", "#1c2610", "#414f27",
          "#274818", "#594000", "#851a1a", "#0d5445"),
    # ---- accessibility ---------------------------------------------------
    Theme("clearsignal", "Clear Signal", True,
          "Colours picked to stay distinct with colour-blindness (Okabe-Ito).",
          "#0b0f14", "#121820", "#1e2733", "#36444f", "#f2f4f7", "#8f9dad",
          "#56b4e9", "#f0e442", "#d96c17", "#009e73"),
    Theme("highcontrast", "High Contrast", True,
          "Pure black and white with strong borders.",
          "#000000", "#000000", "#4d4d4d", "#ffffff", "#ffffff", "#d6d6d6",
          "#00ffff", "#ffff00", "#ff7bff", "#00ff00"),
]

THEMES = {t.key: t for t in _THEMES}  # insertion order = display order


def get_theme(key):
    """Return the theme for ``key``, falling back to the default."""
    return THEMES.get(key) or THEMES[DEFAULT_THEME]


def mix(c1, c2, t):
    """Blend two #rrggbb colours; t=0 -> c1, t=1 -> c2."""
    t = max(0.0, min(1.0, t))
    a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(round(x + (y - x) * t) for x, y in zip(a, b))
