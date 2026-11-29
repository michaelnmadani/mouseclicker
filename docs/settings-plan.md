# Mouse Clicker: settings, what's built and what's left

**Status.** Every setting from the plan's "build first", "build next" and
"later" groups is built. The "leave out" group is still left out (section 5).

Tested on Linux with a simulated screen. **Nothing here has been run on
Windows yet.** Section 3 lists what can only be confirmed there.

---

## 1. What's built

Settings open from the cog at the bottom right. Every change applies straight
away and saves automatically.

| Tab | Setting | Default | What it does |
|---|---|---|---|
| Theme | Theme | Reactor | One of 20 themes |
| Theme | Follow Windows light / dark | Off | Uses your light pick when Windows is light and your dark pick when it is dark, and switches by itself. Picking a tile sets the pick for that tile's kind |
| Clicking | Click type | Single | Single or double click |
| Clicking | Set speed as | Per second | Clicks per second (1–200), or an interval |
| Clicking | Interval unit | Seconds | Milliseconds (5–9999), seconds (1–3600) or minutes (1–600). At slow rates the dial counts down to the next click |
| Clicking | Click at | Pointer | The pointer, or a fixed spot |
| Clicking | Fixed spot | Not set | Press PICK SPOT, move the pointer there, and it is captured after 3 seconds. When clicking, the pointer jumps to the spot, clicks and returns |
| Clicking | Start and stop | Toggle | Toggle with the start key, or click only while it is held (no countdown) |
| Clicking | Remember my values | On | Keeps the rate, button and delay for next time |
| Keys | Start key | F6 | Any letter, number, function key or named key |
| Keys | Stop key | Space | Same choice of keys |
| Keys | Esc also stops | On | |
| Keys | Start key also stops | Off | One key starts and stops |
| Keys | Block the stop key while clicking | **Off** | Windows only. Stops Space reaching the program in front. Off until it's been tried on Windows (section 3) |
| Safety | Stop after clicks | Off (1000) | Ends the run at a count |
| Safety | Stop after minutes | **On (10)** | Ends a forgotten run |
| Safety | Corner stop | On | Pushing the pointer into the top-left corner of the main screen ends the run |
| Safety | Don't click on this window | On | Holds fire while the pointer is over Mouse Clicker, and says so |
| Window | Always on top | On | |
| Window | Reduce motion | Off | Stops the dial animation; numbers still update. Cut idle processor use from about 8% to 2% of one core here |
| Window | Mini window while clicking | Off | Shrinks to a small bar for the run, then comes back. The mini button next to the cog does it by hand |
| Window | Sound on start and stop | Off | |
| Window | Display scale | Auto | Auto follows Windows; or 100, 125, 150, 200% |
| Profiles | Save / load / delete | None | Up to six named sets of the rate, button, delay and clicking options |
| About | Version, download page, settings folder, reset | | Reset keeps your profiles |

The status line also says why a run ended: click limit, time limit, corner
stop, or a failure.

---

## 2. How it was tested

- **56 behaviour checks** drive the real app with real key presses and pointer
  movement on a simulated screen: every setting above, plus the old behaviour.
  A second window records the clicks it receives, so "25 clicks at this spot"
  is measured, not assumed.
- **Restart checks:** values survive closing and reopening; "Remember my
  values" off gives defaults; reset restores defaults and keeps profiles; an old
  settings file from the previous version still loads.
- **Layout:** all seven tabs fit the window at 100, 125, 150 and 200%.
- **Colours:** `tools/check_themes.py` measures every text and background pair,
  including the new switches, buttons and key caps, in all 20 themes. All pass.
- **Could not be tested here:** anything in section 3.

---

## 3. Needs a check on Windows

Most important first.

| What | Why it needs checking | How to check |
|---|---|---|
| **Sharp rendering and scale** | The app now tells Windows it scales itself (so it isn't stretched and blurred) and draws the dial and buttons at the display's scale. The scaling was tested here by simulating 125–200%; the Windows side wasn't | On a display set above 100%, the app should be sharp and laid out as in `docs/scaling.png` |
| **Block the stop key** | It uses a low-level Windows keyboard hook. The logic was tested with simulated key events only. It's off by default for this reason | Turn it on, start clicking in Notepad, press Space: the run stops and no space is typed. Then check Space types normally when not clicking |
| **Click speed at high rates** | The timing fix from the last change is still unconfirmed | Set 200 and read the real rate on the dial |
| **Follow Windows light / dark** | Reads Windows' own setting, which doesn't exist on Linux; tested with a simulated value | Turn it on, switch Windows between light and dark: the app follows within 2 seconds |
| **Always on top** | The switch calls the right function, but there was no window manager here to show the effect | Turn it off; other windows can cover the app |
| **Title bar colour** | Windows-only | The title bar goes light with a light theme and dark with a dark one |
| **Sounds** | Windows-only | Two short notes on start and on stop |
| **Open folder / Open page** | Windows-only calls | The About buttons open Explorer and the browser |
| **Uninstall removes settings** | Installer wasn't run | After uninstalling, `%APPDATA%\MouseClicker` is gone |

---

## 4. Where the build differs from the plan

- **Mini window, not a tray icon.** The plan offered either. A tray icon needs
  two extra libraries and can't be tested without a real desktop, so I built the
  mini window, which could be tested fully.
- **"Check for updates" is a link.** It opens the download page; it doesn't
  check versions. The link currently points at the GitHub releases page, because
  I don't know your website's address. Change `UPDATE_URL` in `version.py` when
  the Software page is live.
- **Fixed spot hands the pointer back.** After each click the pointer returns to
  where you had it, so you can keep working at slow rates. At fast rates it will
  fight you for the pointer; that's unavoidable.
- **The scaling fix came with this.** Display scale needed it.
- **Two defaults to be aware of:** runs now end by themselves after 10 minutes,
  and the top-left corner stops a run. Both are in Safety.

---

## 5. Still left out

Your call on each; none is built.

- **Random timing between clicks.** Mainly used to dodge games' bot detection.
  Easy to add.
- **Record and playback, several click points.** A macro tool: a much bigger,
  different product.
- **Start with Windows.**
- **Tray icon** (see section 4).
- **Running one copy only.** Two copies can still run at once and both answer
  the start key. Not a setting, so not part of this change; small to add.
- **App icon.** Needs artwork.

---

## 6. Review findings: where they stand

| # | Finding | Status |
|---|---|---|
| 1 | Package files in the repo by mistake | Fixed earlier |
| 2 | High click rates probably capped on Windows | Fixed in code; unconfirmed on Windows |
| 3 | Button hints hard to read | Fixed earlier |
| 4 | Display scaling above 100% | **Fixed:** the app scales itself. Needs a look on Windows |
| 5 | Clicking its own controls | **Fixed:** "Don't click on this window", on by default |
| 6 | Space reaches the program in front | **Setting added,** off by default until tried on Windows |
| 7 | Nothing ends a forgotten run | **Fixed:** 10-minute limit on by default, plus click limit and corner stop |
| 8 | Two copies can run at once | Not fixed |
| 9 | Animation uses processor time while idle | **Setting added:** Reduce motion |
| 10 | Start key handled from the listener thread | **Fixed:** key presses are now passed to the window through a queue |
| 11 | A clicking failure left the dial on FIRING | **Fixed:** the run ends and says it failed |
| 12 | No icon, no version shown | **Version added** (About tab). Icon not done |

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
