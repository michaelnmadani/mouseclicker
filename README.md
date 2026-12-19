# Mouse Clicker

A small desktop app that rapidly clicks your mouse until you press the **space bar**.

![Mouse Clicker: standby, arming, firing, complete](docs/preview.png)

## How to use

1. Set the **click rate** (clicks per second, 1–200), the **trigger** (mouse button), and the **arm delay** (seconds, 0–30). Type a number into the box, or use the − / + buttons, the mouse wheel, or the ↑ / ↓ keys.
2. Press **ENGAGE** (or **F6** from anywhere).
3. During the countdown, move your mouse to where you want to click.
4. Press **SPACE** (or **ESC**) at any time to stop.

Clicks happen wherever the mouse pointer is. The circular display shows the countdown, live click count and measured rate. A run also ends by itself after 10 minutes unless you change that in Settings.

The two icons at the bottom right are the **mini window** (shrinks the app to a small bar) and the **settings cog**.

## Settings

Click the cog. Every change applies straight away and is saved automatically.

![The main window and the seven settings tabs](docs/settings.png)

| Tab | What you can set |
|---|---|
| **Theme** | One of 20 themes. Optionally follow Windows' light / dark mode, with your own pick for each. |
| **Clicking** | Single or double click. Speed as clicks per second, or as an interval (every N milliseconds, seconds or minutes). Click at the pointer or at a fixed spot. Toggle with the start key, or click only while it is held. Remember the rate, button and delay for next time. |
| **Keys** | The start key and the stop key. Whether Esc also stops. Whether the start key also stops. Whether to block the stop key from reaching the program in front while clicking (Windows). |
| **Safety** | Stop after a number of clicks. Stop after a number of minutes (on, 10 minutes, by default). Corner stop: pushing the pointer into the top-left corner ends the run. Don't click on Mouse Clicker's own window. |
| **Window** | Always on top. Reduce motion. Mini window while clicking. Sound on start and stop. Display scale (auto, 100, 125, 150, 200%). |
| **Profiles** | Save the current rate, button, delay and clicking options under a name, and load them back. Up to six. |
| **About** | Version, the download page, the settings folder, and reset to defaults. |

![All 20 themes](docs/themes.png)

- 15 dark themes, 3 light ones (Daylight, Ice Station, Retro LCD), and two made for
  accessibility: **Clear Signal** uses colours that stay distinct with
  colour-blindness, and **High Contrast** is black and white with strong borders.
- The app draws itself at your display's scale, so it stays sharp at 125%, 150% and 200%.

![The window at 100%, 150% and 200%](docs/scaling.png)

Settings are kept in `%APPDATA%\MouseClicker\settings.json` on Windows
(`~/.config/MouseClicker` on Linux, `~/Library/Application Support/MouseClicker`
on macOS). Uninstalling removes them.

What was built, what hasn't been tried on Windows yet, and what was left out is in
[docs/settings-plan.md](docs/settings-plan.md).

## For developers

| File | What it holds |
|---|---|
| `mouseclicker.py` | The main window; start here |
| `engine.py` | The clicking itself, on a background thread |
| `config.py` | Every setting: defaults, validation, the settings file |
| `settings_view.py` | The Settings panel and its tabs |
| `widgets.py` | The custom buttons, switches and number boxes, and theming / scaling |
| `themes.py` | The 20 themes: ten colours each |
| `winutil.py` | Windows-specific helpers; all safe to call on other systems |
| `version.py` | The version (stamped in by the build) and the update link |

After adding or changing a theme, run `python tools/check_themes.py`. It checks every
text colour against its background and fails if any is hard to read.

## Download for Windows

Mouse Clicker is free. Download **MouseClicker.exe** from the
[latest release](https://github.com/michaelnmadani/mouseclicker/releases/latest)
and double-click it. There's nothing to install. This direct link always gets
the newest version:
<https://github.com/michaelnmadani/mouseclicker/releases/latest/download/MouseClicker.exe>

The app isn't code-signed, so Windows SmartScreen may show "Windows protected
your PC". Choose **More info → Run anyway**. The warning fades as more people
run it without problems.

### The web installer (later)

`installer/MouseClickerSetup.iss` builds **MouseClickerSetup.exe**, a small
installer that downloads the newest `MouseClicker.exe` from the latest release,
checks its SHA-256 against the published checksum, and installs it for the
current user (no admin rights needed), with a Start menu shortcut, an optional
desktop shortcut and an uninstaller. It isn't published yet. It downloads
without signing in, so it only works while this repository is public.

## Testing the installer before a release

Every push builds a test bundle. Open **Actions → Build Windows EXE**, pick the
latest run, and download **MouseClicker-windows**. Unzip it into one folder and
run **MouseClickerSetup-LocalTest.exe**.

The test installer does everything the real one does except download. It takes
`MouseClicker.exe`, `MouseClicker.exe.sha256` and `version.txt` from its own
folder, checks the checksum, and installs with shortcuts and an uninstaller.

Things to try:
1. **Install.** It should open from the Start menu, and appear in Settings → Apps.
   That version shows as `0.0.0-dev+<commit>` for test builds.
2. **Run it again** with Mouse Clicker open. It should close the app and reinstall.
3. **A broken download.** Change one character in `MouseClicker.exe.sha256` and
   run the test installer. It should refuse to install.
4. **Uninstall** from Settings → Apps. The shortcuts and the folder go.

Don't use `MouseClickerSetup.exe` from that bundle yet. It downloads from the
latest public release, which doesn't exist yet.

## Releasing

**A new app version** (any time you change the app). Easiest, from the browser:

1. Open the repo's **Actions** tab and pick **Build Windows EXE** on the left.
2. Click the grey **Run workflow** button on the right. In the panel that drops
   down, type the version (for example `1.0.0`) in the box, which is required,
   then click the green **Run workflow** button at the bottom of the panel.
3. After about a minute the release appears under **Releases**, with
   `MouseClicker.exe`, `MouseClicker.exe.sha256` and `version.txt` attached.

Or push a tag from your own computer, which does the same:

```bash
git tag v1.3.0
```
```bash
git push origin v1.3.0
```

A release you make by hand on the **Releases** page with a `v` tag also works:
the build attaches the files to it.

App releases are marked **latest**, so
`https://github.com/michaelnmadani/mouseclicker/releases/latest` always shows the
newest one, and everyone who runs the installer from then on gets it. Release
files can be downloaded by anyone only while the repository is public.

**A new installer** (only when `installer/MouseClickerSetup.iss` changes), by tag:

```bash
git tag installer-v2
```
```bash
git push origin installer-v2
```

This publishes `MouseClickerSetup.exe` in its own release, never marked
latest. SmartScreen builds trust per file, so leaving the installer unchanged
between app versions keeps the trust it has earned.

**After each app release**, submit the new `MouseClicker.exe` to Microsoft as a
software developer at <https://www.microsoft.com/wdsi/filesubmission>. This
clears false virus detections, which apps built with PyInstaller often get.

Every ordinary push also builds all of the files as a run artifact
(**Actions → Build Windows EXE → MouseClicker-windows**) without publishing anything.

## Run from source

Requires Python 3.9+.

```bash
pip install -r requirements.txt
python mouseclicker.py
```

On macOS, grant your terminal (or the app) **Accessibility** and **Input Monitoring** permissions in System Settings → Privacy & Security, otherwise clicks and the space-bar stop key won't work.

## Note

By default, pressing Space while clicking also types a space into whatever app is
focused, because the key isn't blocked. On Windows, turn on **Settings → Keys →
Block the stop key while clicking** to stop that.
