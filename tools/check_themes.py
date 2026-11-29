"""Check every theme for readable colours. Run: python tools/check_themes.py

Measures the WCAG contrast ratio of each text/background pair the app really
draws, including the mixed tints (button fills, selected cells, dial labels).
Exits with an error if any pair is below its target.

Targets (WCAG 2.2): 7:1 for main text and 4.5:1 for everything else,
including the small hints. The mix amounts below must match the ones used
in mouseclicker.py.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from themes import THEMES, mix  # noqa: E402


def _lin(v):
    v /= 255
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def rgb(c):
    return [int(c[i:i + 2], 16) for i in (1, 3, 5)]


def luminance(c):
    r, g, b = (_lin(v) for v in rgb(c))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def lab(c):
    r, g, b = (_lin(v) for v in rgb(c))
    x = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047
    y = 0.2126 * r + 0.7152 * g + 0.0722 * b
    z = (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883
    f = lambda t: t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116
    return 116 * f(y) - 16, 500 * (f(x) - f(y)), 200 * (f(y) - f(z))


def delta_e(a, b):
    return sum((p - q) ** 2 for p, q in zip(lab(a), lab(b))) ** 0.5


# Machado, Oliveira & Fernandes (2009) colour-blindness simulation, severity 1.
CVD = {
    "protanopia": [(0.152286, 1.052583, -0.204868), (0.114503, 0.786281, 0.099216), (-0.003882, -0.048116, 1.051998)],
    "deuteranopia": [(0.367322, 0.860646, -0.227968), (0.280085, 0.672501, 0.047413), (-0.011820, 0.042940, 0.968881)],
    "tritanopia": [(1.255528, -0.076749, -0.178779), (-0.078411, 0.930809, 0.147602), (0.004733, 0.691367, 0.303900)],
}


def simulate(c, kind):
    lin = [_lin(v) for v in rgb(c)]
    out = []
    for row in CVD[kind]:
        v = max(0.0, min(1.0, sum(m * x for m, x in zip(row, lin))))
        v = 12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055
        out.append(round(v * 255))
    return "#%02x%02x%02x" % tuple(out)


def pairs(t):
    """(label, foreground, background, target ratio) for everything drawn."""
    states = {"accent": t.accent, "arm": t.arm, "fire": t.fire, "done": t.done}
    out = [
        ("text on bg", t.text, t.bg, 7),
        ("text on panel", t.text, t.panel, 7),
        ("muted on bg", t.muted, t.bg, 4.5),
        ("muted on panel", t.muted, t.panel, 4.5),
        ("selected cell text", t.text, mix(t.panel, t.accent, 0.25), 4.5),
        ("typed selection", t.text, mix(t.bg, t.accent, 0.3), 4.5),
        ("PARAMETERS label", mix(t.accent, t.panel, 0.15), t.panel, 4.5),
        ("cancelled dial label", t.muted, mix(t.bg, t.muted, 0.10), 4.5),
    ]
    for name, c in states.items():
        out += [
            (f"{name} on bg", c, t.bg, 4.5),
            (f"{name} on panel", c, t.panel, 4.5),
            (f"{name} dial label", c, mix(t.bg, c, 0.10), 4.5),
        ]
    for name in ("accent", "arm", "fire"):  # small text buttons in Settings
        c = states[name]
        out += [
            (f"{name} text button", c, mix(t.bg, c, 0.10), 4.5),
            (f"{name} text button hover", t.text, mix(t.bg, c, 0.28), 4.5),
        ]
    out += [
        ("key cap", t.text, t.panel, 7),
        ("key cap while choosing", t.arm, t.panel, 4.5),
        ("cog while open", t.text, mix(t.bg, t.accent, 0.28), 4.5),
    ]
    for name in ("accent", "fire"):  # the two big buttons
        c = states[name]
        out += [
            (f"{name} button label and hint", c, mix(t.panel, c, 0.10), 4.5),
            (f"{name} button hover", t.text, mix(t.panel, c, 0.28), 4.5),
        ]
    return out


def main():
    failures = 0
    print(f"{'theme':<14}{'worst pair':<26}{'ratio':>6}  {'state colours apart':>20}")
    for t in THEMES.values():
        worst = min(((contrast(f, b) / target, name, contrast(f, b), target)
                     for name, f, b, target in pairs(t)))
        for name, f, b, target in pairs(t):
            if contrast(f, b) < target:
                failures += 1
                print(f"  FAIL {t.key}: {name} is {contrast(f, b):.2f}:1, needs {target}:1")
        cols = [t.accent, t.arm, t.fire, t.done]
        apart = min(delta_e(a, b) for i, a in enumerate(cols) for b in cols[i + 1:])
        if apart < 20:
            failures += 1
            print(f"  FAIL {t.key}: two state colours are too alike (difference {apart:.0f}, needs 20)")
        if t.key == "highcontrast" and contrast(t.dim, t.bg) < 3:
            failures += 1
            print("  FAIL highcontrast: borders need 3:1")
        print(f"{t.key:<14}{worst[1]:<26}{worst[2]:>5.1f}:1  {apart:>20.0f}")

    # The colour-blind-safe theme must keep its four state colours apart
    # under each simulated type of colour-blindness.
    t = THEMES["clearsignal"]
    cols = [t.accent, t.arm, t.fire, t.done]
    for kind in CVD:
        sim = [simulate(c, kind) for c in cols]
        apart = min(delta_e(a, b) for i, a in enumerate(sim) for b in sim[i + 1:])
        print(f"clearsignal under {kind:<13} state colours apart: {apart:.0f}")
        if apart < 15:
            failures += 1
            print(f"  FAIL clearsignal: colours merge under {kind}")

    print(f"\n{len(THEMES)} themes checked, {failures} problem(s).")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
