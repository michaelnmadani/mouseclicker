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

Mouse Clicker will be sold through the store on Mike's website. Buyers get
**MouseClickerSetup.exe**, a small installer that downloads the newest
`MouseClicker.exe`, checks its SHA-256 against the published checksum, and
installs it for the current user (no admin rights needed) with a Start menu
shortcut, an optional desktop shortcut and an uninstaller. Running setup again
upgrades to the newest version.

This repository stays **private**. Right now `installer/MouseClickerSetup.iss`
points at this repo's public "latest release" URL, which a private repo doesn't
serve. When the store is built, the installer will ask for the buyer's license
key and download through the store instead. The store checks the key, then
fetches the latest release from this repo with a read-only token. Until then,
test builds come from the Actions artifacts (below).

Windows SmartScreen may warn because the installer isn't signed yet; choose
**More info → Run anyway**.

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
Once the store is live, everyone who runs the installer from then on gets the new version.
Releases in a private repo stay private; publishing one doesn't make the app downloadable.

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
