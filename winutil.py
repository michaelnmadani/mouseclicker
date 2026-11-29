"""Things that depend on the operating system.

Every function here is safe to call on any system and never raises: where a
feature is Windows-only it simply does nothing (or reports "unknown") elsewhere.
"""

import os
import subprocess
import sys
import threading

WINDOWS = sys.platform == "win32"


def enable_sharp_rendering():
    """Tell Windows this app scales itself, so it isn't stretched and blurred.

    Must run before the first window is created. With it on, Tk learns the
    real display scale and the app sizes its text and drawings to match.
    """
    if not WINDOWS:
        return
    try:
        import ctypes
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)  # system DPI aware
        except Exception:
            ctypes.windll.user32.SetProcessDPIAware()       # Windows 7 / 8.0
    except Exception:
        pass


def system_prefers_dark():
    """True if Windows is in dark mode, False for light, None if unknown."""
    if not WINDOWS:
        return None
    try:
        import winreg
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize")
        try:
            value, _ = winreg.QueryValueEx(key, "AppsUseLightTheme")
        finally:
            winreg.CloseKey(key)
        return value == 0
    except Exception:
        return None


def set_title_bar(root, dark):
    """Match the Windows 10/11 title bar to the theme (dark or light)."""
    if not WINDOWS:
        return
    try:
        import ctypes
        hwnd = ctypes.windll.user32.GetParent(root.winfo_id())
        value = ctypes.c_int(1 if dark else 0)
        for attr in (20, 19):  # DWMWA_USE_IMMERSIVE_DARK_MODE (new, old)
            if ctypes.windll.dwmapi.DwmSetWindowAttribute(
                    hwnd, attr, ctypes.byref(value), ctypes.sizeof(value)) == 0:
                break
        # Ask Windows to redraw the frame so a theme change shows at once:
        # SWP_NOSIZE | SWP_NOMOVE | SWP_NOZORDER | SWP_FRAMECHANGED.
        ctypes.windll.user32.SetWindowPos(hwnd, 0, 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0004 | 0x0020)
    except Exception:
        pass


def beep(root, kind):
    """A short sound: a rising note for "start", a falling one for "stop"."""
    if WINDOWS:
        def play():
            try:
                import winsound
                for freq, ms in ((660, 60), (990, 90)) if kind == "start" else ((660, 60), (440, 110)):
                    winsound.Beep(freq, ms)
            except Exception:
                pass
        threading.Thread(target=play, daemon=True).start()
    else:
        try:
            root.bell()
        except Exception:
            pass


def open_folder(path):
    """Show a folder in the system's file manager. Returns True if it tried."""
    try:
        os.makedirs(path, exist_ok=True)
        if WINDOWS:
            os.startfile(path)  # noqa: S606 - opening the user's own settings folder
        elif sys.platform == "darwin":
            subprocess.Popen(["open", path])
        else:
            subprocess.Popen(["xdg-open", path], stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL)
        return True
    except Exception:
        return False


def open_url(url):
    try:
        import webbrowser
        return bool(webbrowser.open(url))
    except Exception:
        return False
