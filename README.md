# Mouse Clicker

A small desktop app that rapidly clicks your mouse until you press the **space bar**.

![Mouse Clicker: standby, arming, firing, complete](docs/preview.png)

## How to use

1. Set the **click rate** (clicks per second, 1–200), the **trigger** (mouse button), and the **arm delay** (seconds, 0–30). Type a number into the box, or use the − / + buttons, the mouse wheel, or the ↑ / ↓ keys.
2. Press **ENGAGE** (or **F6** from anywhere).
3. During the countdown, move your mouse to where you want to click.
4. Press **SPACE** (or **ESC**) at any time to stop.

Clicks happen wherever the mouse pointer is. The window stays on top, and the circular display shows the countdown, live click count and measured rate.

## Install on Windows

Download **MouseClickerSetup.exe** from the latest
[release](https://github.com/michaelnmadani/mouseclicker/releases/latest) and run it.

The setup program is small: it downloads the newest `MouseClicker.exe` from the
latest GitHub Release, checks its SHA-256 against the published checksum, and
installs it for your user account (no admin rights needed) with a Start menu
shortcut, an optional desktop shortcut and an uninstaller. Run setup again at
any time to upgrade to the newest version.

Windows SmartScreen may warn because the installer isn't signed yet; choose
**More info → Run anyway**.

> The installer downloads anonymously, so the release has to be readable without
> signing in. That means a **public** repository (or a public releases repository).

### Publishing a new version

Tag a commit and push the tag:

```bash
git tag v1.3.0
```
```bash
git push origin v1.3.0
```

GitHub Actions builds the app and the installer and publishes a release with
`MouseClickerSetup.exe`, `MouseClicker.exe` and `MouseClicker.exe.sha256`.
Everyone who runs the installer from then on gets the new version.

Every ordinary push also builds all three files as a run artifact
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
