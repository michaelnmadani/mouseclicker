# Mouse Clicker: app review and settings plan

**Status.** The 20 themes and the settings cog are built. Section 3, the other
settings, is a **proposal only**: nothing in it is built.

Tested here on Linux with a simulated screen. Nothing in this change has been
run on Windows yet.

---

## 1. What was built

- **Settings cog**, bottom right of the window. It opens a Settings view in the
  same window; the cog (same corner), the ✕, or Esc closes it.
- **20 themes.** Each tile is drawn in its own colours with four swatches
  (standby, arming, firing, finished). Click one and the whole app changes
  straight away. Arrow keys step through them.
- **The choice is remembered** in `%APPDATA%\MouseClicker\settings.json`. A
  missing or damaged file falls back to the default theme. Uninstalling removes
  the file.
- **Pressing F6 while Settings is open** closes it and starts, so the dial is
  visible while clicking.

| # | Theme | Kind | Idea |
|---|---|---|---|
| 1 | Reactor | Dark | The original navy and neon cyan |
| 2 | Synthwave | Dark | Night-drive purple, hot pink, cyan |
| 3 | Matrix | Dark | Green phosphor on black |
| 4 | Amber CRT | Dark | Warm amber terminal |
| 5 | Arctic | Dark | Soft frost blues, low glare |
| 6 | Deep Space | Dark | Near-black with violet |
| 7 | Red Alert | Dark | Battle-stations red |
| 8 | Vaporwave | Dark | Pastel teal and pink on plum |
| 9 | Stealth | Dark | Graphite and grey, almost no colour |
| 10 | Blueprint | Dark | White ink on drafting blue |
| 11 | Toxic | Dark | Acid green, purple warning |
| 12 | Aurora | Dark | Northern lights over dark teal |
| 13 | Solar Flare | Dark | Ember orange on charred brown |
| 14 | Sakura | Dark | Cherry blossom on dark plum |
| 15 | Royal Gold | Dark | Gold leaf on midnight |
| 16 | Daylight | Light | Clean light theme for bright rooms |
| 17 | Ice Station | Light | Cool white and glacier teal |
| 18 | Retro LCD | Light | Olive handheld screen, dark ink |
| 19 | Clear Signal | Accessibility | State colours that stay distinct with colour-blindness |
| 20 | High Contrast | Accessibility | Black and white, strong borders |

**Readability is checked, not eyeballed.** `tools/check_themes.py` measures
every text and background pair the app draws, in every theme, against the WCAG
targets: 7:1 for main text and 4.5:1 for everything else. All 20 pass. Clear
Signal is based on the Okabe-Ito palette and is also checked under simulated
red-, green- and blue-blind vision. In every theme the state is also written in
words ("ARMING", "FIRING"), so colour is never the only cue.

---

## 2. Review findings

| # | Finding | How I know | Status |
|---|---|---|---|
| 1 | **Four downloaded package files were in the repo by mistake** (my error in the very first build step). | Listed in the repo's tracked files. | **Fixed:** removed. They stay in the history, which is harmless: they are public packages. |
| 2 | **High click rates are probably slower than the setting on Windows.** The pause between clicks used a timer that Windows rounds up to about 15 ms, which would cap the rate near 64 a second however high it is set. | Python's bug tracker documents the rounding. Not reproducible here: Linux timers are precise, and the app measures 200.0 a second at the 200 setting. | **Fixed in code, unverified on Windows.** To check: set 200 and read the rate on the dial, which shows the real figure. |
| 3 | **Button hints were hard to read.** "[ SPACE / ESC ]" on ABORT measured 2.5:1 against a recommended 4.5:1. | Measured. | **Fixed:** hints and dial labels now use the full colour. The default theme's grey labels are also slightly brighter. |
| 4 | **Display scaling above 100%** (common on laptops). Either the app looks slightly blurry, or the text grows while the dial and buttons don't, as in `docs/review-scaling.png`. Which one you get depends on how the packaged app declares itself to Windows, and I couldn't confirm that. | Simulated 150% and 200% here. | **Not fixed.** Proposal: make the drawn parts scale with the text, then turn on sharp rendering. It needs a look on a real Windows screen, so I've left it for your go-ahead. |
| 5 | **Starting with the pointer over Mouse Clicker itself clicks its own controls.** | Tested: pointer over the rate's "−", F6, and the setting went from 20 to 1. | Not fixed. See "Don't click on Mouse Clicker itself" below. |
| 6 | **Space also reaches the program in front.** It types a space, or presses whatever button has focus there. | By design of the key listener. | Not fixed. See "Block the stop key" below. |
| 7 | **Nothing ends a forgotten run.** It clicks until Space is pressed. | Code. | Not fixed. See the safety settings below. |
| 8 | **Two copies can run at once**, and both answer F6, doubling the clicks. | Code: no single-copy check. | Not fixed. Small to add. |
| 9 | **The animation uses processor time while idle:** about 8% of one core here. | Measured on Linux with a simulated screen; Windows will differ. | Not fixed. Slowing the idle animation would cut it; ties in with "Reduce motion". |
| 10 | **The F6 handler touches the window from the key-listener thread.** Low risk, and it worked in every test, but it isn't the officially safe pattern. | Code. | Not fixed. Worth tidying when hotkeys become changeable. |
| 11 | **If clicking failed mid-run, the dial would stay on FIRING.** Rare. | Code: no error handling in the click loop. | Not fixed. |
| 12 | **No app icon and no version shown.** The window and the .exe use the default icon. | Looking at it. | Not fixed. The icon needs artwork; the version belongs in an About section. |

---

## 3. Recommended settings (planning only)

### What other auto clickers offer

From product pages and feature lists for OP Auto Clicker, GS Auto Clicker, Speed
AutoClicker and several open-source ones (I could not open most pages directly
from this session, so this rests on search summaries):

- **Nearly all:** click interval, mouse button, a changeable start/stop hotkey
  (F6 is the usual default, which this app already matches), single or double
  click, and "repeat N times or until stopped".
- **Common:** click at the pointer or at a fixed spot, remembering settings
  between sessions, hold-to-click versus toggle, always on top.
- **Some:** recording and playing back click sequences, several click points,
  minimise to tray, start with Windows, window opacity, click limits and
  auto-stop timers, random timing.

### Recommendations

**Build first.** Small, and they close findings above.

| Setting | What it does | Why |
|---|---|---|
| Remember my values | Keeps the click rate, button and delay between sessions | The most common convenience; the settings file already exists |
| Stop after N clicks | Ends the run at a count; off by default | Standard feature; finding 7 |
| Stop after N minutes | Ends the run on a timer. I'd default this to **on, 10 minutes** | Safety net for a forgotten run; finding 7 |
| Change the hotkeys | Pick the start key and the stop keys; turn Esc on or off; optional single key that toggles start/stop | Space and Esc clash with many games and apps |
| Block the stop key while clicking | Space stops the clicker and is not passed to the program in front | Finding 6. Windows only; the library documents how, with a known pitfall, so it needs real testing |
| Don't click on Mouse Clicker itself | Skips clicks while the pointer is over this window | Finding 5 |
| Always on top | On or off. It's always on today | One line; some people find it in the way |
| Reduce motion | Stops the dial animation, keeping the numbers | Accessibility, and it fixes finding 9 |
| About | Version, a "check for updates" link to the software page, reset to defaults, open the settings folder | Finding 12; needed once it's public |

**Build next.** More work, clear value.

| Setting | What it does | Note |
|---|---|---|
| Click type | Single or double | Standard elsewhere |
| Slow rates | Enter the gap between clicks (milliseconds, seconds, minutes) as an alternative to clicks per second | Today the slowest is 1 a second, so "one click every 5 seconds" is impossible |
| Fixed position | Click at a spot you pick, not at the pointer | Lets you keep using the mouse elsewhere |
| Hold to click | Clicks only while a key is held | Common in gaming-focused clickers |
| Display scale | 100 / 125 / 150%, with the scaling fix from finding 4 | Do the fix first |
| Pointer-in-corner stop | Flick the pointer to the top-left corner to stop | A well-known safety convention from automation tools; a backup if the keyboard is busy |

**Later, if wanted.** Minimise to tray or a compact mini-window, a sound on
start and stop, a theme that follows Windows' light or dark mode, and saved
profiles (named sets of values).

**I'd leave these out.**

- **Random timing between clicks.** It's offered mainly so games' bot detection
  can't spot the clicker. The claims that it works come from sales pages, not
  tests, and it would tie your site to helping people break game rules. Your
  call; it's easy to add.
- **Record and playback, several click points.** That's a macro tool: a much
  bigger and different product.
- **Start with Windows.** An auto clicker that launches itself is more worrying
  than useful.
- **Window opacity.** Rare, and the themes cover the need.

### How the Settings view would grow

The view is one page of themes today. With more settings it gets a row of tabs
under the title, each fitting the same window:

```
◢ SETTINGS                                   ✕
THEME   CLICKING   HOTKEYS   SAFETY   ABOUT
```

- **Theme:** the 20 tiles, Reduce motion, Display scale
- **Clicking:** remember values, click type, slow rates, fixed position, hold to click
- **Hotkeys:** start key, stop keys, block the stop key
- **Safety:** stop after N clicks, stop after N minutes, corner stop, don't click on itself
- **About:** version, updates, reset, settings folder, always on top

Every setting applies immediately and saves automatically, as the theme does.
There's no Save button to forget.

---

## 4. Decisions for you

1. **Scaling (finding 4).** Shall I fix it? It would help to know your display
   scale (Windows Settings → System → Display → Scale) and whether the app looks
   sharp, blurry, or laid out wrongly there.
2. **Which settings to build.** Is the "build first" list right, and should the
   10-minute auto-stop be on by default?
3. **Random timing.** Leave out, as I suggest, or include?

---

## Sources

- Auto clicker features: [OP Auto Clicker review](https://www.softwaretestinghelp.com/op-auto-clicker-review/), [How to use OP Auto Clicker](https://windowsreport.com/how-to-use-op-auto-clicker/), [Clickett](https://www.github.com/NathanDagDane/Clickett), [Wone Auto Clicker](https://sourceforge.net/projects/auto-clicker-wone/), [Speed AutoClicker listing](https://sourceforge.net/app/speed-autoclicker/), [TMHSDigital autoclicker](https://awesome.ecosyste.ms/projects/github.com%2Ftmhsdigital%2Fautoclicker), [Auto clicker (Wikipedia)](https://en.wikipedia.org/wiki/Auto_clicker)
- Games and detection: [Can you get banned for using an auto clicker in Roblox?](https://primagames.com/tips/can-you-get-banned-for-using-an-auto-clicker-in-roblox-answered), [Roblox developer forum thread](https://devforum.roblox.com/t/antiautoclick-detects-autoclicking-in-multiple-ways/1274538/43)
- Windows timer precision: [queue timeouts average 14.5 ms on Windows](https://bugs.python.org/issue34535), [time.sleep uses a high-resolution timer](https://www.python.org/pipermail/new-bugs-announce/2021-October/044192.html), [time.sleep waitable timer change](https://www.python.org/pipermail/python-checkins/2021-September/172485.html)
- Colour and contrast: [WebAIM on contrast](https://webaim.org/articles/contrast/), [W3C non-text contrast](https://www.w3.org/WAI/WCAG21/Understanding/non-text-contrast), [Okabe-Ito palette (NYU)](https://siegal.bio.nyu.edu/color-palette/), [Okabe-Ito hex codes](https://conceptviz.app/blog/okabe-ito-palette-hex-codes-complete-reference)
- Display scaling: [tkinter-unblur](https://pypi.org/project/tkinter-unblur/), [tkinter and SetProcessDPIAware](https://www.python.org/pipermail/python-bugs-list/2021-November/495636.html), [mozregression DPI bug](https://bugzilla.mozilla.org/show_bug.cgi?id=1701671)
- Blocking a key: [pynput FAQ](https://pynput.readthedocs.io/en/stable/faq.html), [pynput issue 170](https://github.com/moses-palmer/pynput/issues/170)
- Settings location and title bar: [AppData folders explained](https://www.advancedinstaller.com/appdata-localappdata-programdata.html), [Dark mode title bar](https://learn.microsoft.com/en-us/answers/questions/1189653/why-doesnt-my-title-bar-switch-to-dark-mode), [Apply Windows themes](https://learn.microsoft.com/windows/apps/desktop/modernize/apply-windows-themes)
- Corner stop convention: [PyAutoGUI documentation](https://pyautogui.readthedocs.io/)
- Theme pickers: [OpenReplay on theme switchers](https://blog.openreplay.com/theme-switcher-css-variables/), [Light/Dark/System setting design](https://vale.rocks/micros/20260810-0330)
