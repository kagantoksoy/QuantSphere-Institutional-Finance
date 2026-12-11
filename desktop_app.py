import os
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

LOG_PATH = os.path.join(BASE_DIR, "runtime.log")
if sys.stdout is None:
    sys.stdout = open(LOG_PATH, "a", encoding="utf-8", buffering=1)
if sys.stderr is None:
    sys.stderr = open(LOG_PATH, "a", encoding="utf-8", buffering=1)

import time
import socket
import shutil
import threading
import subprocess
import urllib.request
import uvicorn
from server import app
from icon_builder import ensure_quantsphere_ico

WINDOW_TITLE = "QuantSphere"
ICO_PATH = os.path.join(BASE_DIR, "ui", "quantsphere.ico")


def apply_windows_window_chrome(title: str, ico_path: str):
    """Focuses window in foreground and sets the custom QS taskbar/window icon on Windows."""
    if os.name != "nt":
        return
    try:
        import ctypes
        user32 = ctypes.windll.user32
        hwnd = user32.FindWindowW(None, title)
        if hwnd:
            user32.ShowWindow(hwnd, 9)  # SW_RESTORE
            user32.SetForegroundWindow(hwnd)
            if os.path.exists(ico_path):
                hicon = user32.LoadImageW(0, ico_path, 1, 0, 0, 0x00000010 | 0x00000040)
                if hicon:
                    user32.SendMessageW(hwnd, 0x0080, 0, hicon)  # WM_SETICON ICON_SMALL
                    user32.SendMessageW(hwnd, 0x0080, 1, hicon)  # WM_SETICON ICON_BIG
    except Exception:
        pass


def show_windows_error(title: str, message: str):
    if os.name == "nt":
        try:
            import ctypes
            ctypes.windll.user32.MessageBoxW(0, message, title, 0x10)
        except Exception:
            pass


def find_free_port(preferred: int = 8050) -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        if s.connect_ex(("127.0.0.1", preferred)) != 0:
            return preferred
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def start_backend(port: int):
    uvicorn.run(
        app,
        host="127.0.0.1",
        port=port,
        log_config=None,
        access_log=False,
    )


def wait_for_server(url: str, timeout: float = 15.0) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=1.0) as resp:
                if resp.status == 200:
                    return True
        except Exception:
            time.sleep(0.2)
    return False


def open_fallback_app_window(url: str):
    candidates = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    ]
    for exe in candidates:
        if os.path.exists(exe):
            subprocess.Popen([exe, f"--app={url}", "--start-maximized", "--new-window"])
            return
    for cmd in ("msedge", "chrome", "google-chrome", "chromium"):
        found = shutil.which(cmd)
        if found:
            subprocess.Popen([found, f"--app={url}", "--start-maximized", "--new-window"])
            return
    import webbrowser
    webbrowser.open(url)


class DesktopWindowBridge:
    """Exposes native window controls to the dark integrated header bar."""

    def __init__(self):
        self.window = None
        self.is_maximized = False

    def minimize(self):
        if self.window:
            self.window.minimize()

    def toggle_maximize(self):
        if not self.window:
            return
        if self.is_maximized:
            self.window.restore()
            self.is_maximized = False
        else:
            self.window.maximize()
            self.is_maximized = True

    def close(self):
        if self.window:
            self.window.destroy()


def launch():
    try:
        ensure_quantsphere_ico(ICO_PATH)
        port = find_free_port(8050)
        base_url = f"http://127.0.0.1:{port}"

        srv_thread = threading.Thread(target=start_backend, args=(port,), daemon=True)
        srv_thread.start()

        if not wait_for_server(f"{base_url}/api/health", timeout=15.0):
            show_windows_error(
                "QuantSphere — Startup Error",
                f"Backend server failed to start on {base_url}.\nCheck {LOG_PATH} for details.",
            )
            return

        try:
            import webview

            bridge = DesktopWindowBridge()
            window = webview.create_window(
                title=WINDOW_TITLE,
                url=base_url,
                width=1460,
                height=920,
                min_size=(1100, 700),
                background_color="#07090E",
                frameless=True,
                easy_drag=False,
                focus=True,
                js_api=bridge,
            )
            bridge.window = window

            def on_shown():
                try:
                    window.restore()
                    window.maximize()
                    bridge.is_maximized = True
                except Exception:
                    pass
                apply_windows_window_chrome(WINDOW_TITLE, ICO_PATH)

            window.events.shown += on_shown
            webview.start()
        except Exception as wv_err:
            print(f"[INFO] pywebview unavailable ({wv_err}), using native browser app window.")
            open_fallback_app_window(base_url)
            while True:
                time.sleep(1.0)

    except Exception as exc:
        import traceback
        print(traceback.format_exc())
        show_windows_error("QuantSphere — Fatal Error", str(exc))


if __name__ == "__main__":
    launch()