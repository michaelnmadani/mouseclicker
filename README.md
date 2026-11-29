# Mouse Clicker

A small desktop app that rapidly clicks your mouse until you press the **space bar**.

![Mouse Clicker: standby, arming, firing, complete](docs/preview.png)

## How to use

1. Set the **click rate** (clicks per second, 1–200), the **trigger** (mouse button), and the **arm delay** (seconds, 0–30). Type a number into the box, or use the − / + buttons, the mouse wheel, or the ↑ / ↓ keys.
2. Press **ENGAGE** (or **F6** from anywhere).
3. During the countdown, move your mouse to where you want to click.
4. Press **SPACE** (or **ESC**) at any time to stop.

Clicks happen wherever the mouse pointer is. The window stays on top, and the circular display shows the countdown, live click count and measured rate.

## Themes and settings

Click the **cog** at the bottom right to open Settings and pick one of **20 themes**.
The change shows straight away and is remembered next time. In Settings, the arrow
keys step through the themes and Esc closes the panel.

![The settings cog and the theme picker](docs/settings.png)

![All 20 themes](docs/themes.png)

- 15 dark themes, 3 light ones (Daylight, Ice Station, Retro LCD), and two made for
  accessibility: **Clear Signal** uses colours that stay distinct with
  colour-blindness, and **High Contrast** is black and white with strong borders.
- The choice is saved in `%APPDATA%\MouseClicker\settings.json` on Windows
  (`~/.config/MouseClicker` on Linux, `~/Library/Application Support/MouseClicker`
  on macOS). Uninstalling removes it.
- Themes live in `themes.py`: ten colours each. After adding or changing one, run
  `python tools/check_themes.py`, which checks every text colour is readable
  against its background.

Other settings that are planned but not built are in
[docs/settings-plan.md](docs/settings-plan.md), along with a review of the app.

## Install on Windows

Mouse Clicker is free. Get **MouseClickerSetup.exe** from the Software section of
Mike's website. It's a small installer that downloads the newest
`MouseClicker.exe` from this repo's latest GitHub Release, checks its SHA-256
against the published checksum, and installs it for the current user (no admin
rights needed). It adds a Start menu shortcut, an optional desktop shortcut and
an uninstaller. Run setup again any time to upgrade to the newest version.

The app isn't code-signed, so Windows SmartScreen may show "Windows protected
your PC". Choose **More info → Run anyway**. The warning fades as more people
install it without problems.

> The installer downloads without signing in, so this repository's releases must
> be public for it to work.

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

There are two kinds of release, published by pushing a tag. GitHub Actions does
the rest.

**A new app version** (any time you change the app):

```bash
git tag v1.3.0
```
```bash
git push origin v1.3.0
```

This publishes `MouseClicker.exe`, `MouseClicker.exe.sha256` and `version.txt`
as the **latest** release. Everyone who runs the installer from then on gets it.

**A new installer** (only when `installer/MouseClickerSetup.iss` changes):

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

Pressing space while clicking also types a space into whatever app is focused — that's expected, since the key isn't blocked.
