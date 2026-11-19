# Mouse Clicker

A small desktop app that rapidly clicks your mouse until you press the **space bar**.

![Mouse Clicker: standby, arming, firing, complete](docs/preview.png)

## How to use

1. Set the **click rate** (clicks per second, 1–200), the **trigger** (mouse button), and the **arm delay** (seconds, 0–30). Type a number into the box, or use the − / + buttons, the mouse wheel, or the ↑ / ↓ keys.
2. Press **ENGAGE** (or **F6** from anywhere).
3. During the countdown, move your mouse to where you want to click.
4. Press **SPACE** (or **ESC**) at any time to stop.

Clicks happen wherever the mouse pointer is. The window stays on top, and the circular display shows the countdown, live click count and measured rate.

## Get the Windows .exe (no Python needed)

Every push builds a Windows executable with GitHub Actions:

1. Open the repo's **Actions** tab → **Build Windows EXE** → latest run.
2. Download the **MouseClicker-windows** artifact, unzip, and run `MouseClicker.exe`.

Windows SmartScreen may warn because the exe isn't signed; choose **More info → Run anyway**.

## Run from source

Requires Python 3.9+.

```bash
pip install -r requirements.txt
python mouseclicker.py
```

On macOS, grant your terminal (or the app) **Accessibility** and **Input Monitoring** permissions in System Settings → Privacy & Security, otherwise clicks and the space-bar stop key won't work.

## Note

Pressing space while clicking also types a space into whatever app is focused — that's expected, since the key isn't blocked.
