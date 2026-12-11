import os
import sys
import subprocess
from icon_builder import ensure_quantsphere_ico


def create_desktop_shortcut():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    target_script = os.path.join(base_dir, "desktop_app.py")
    ico_path = ensure_quantsphere_ico(os.path.join(base_dir, "ui", "quantsphere.ico"))

    if not os.path.exists(target_script):
        print(f"[ERROR] desktop_app.py not found in: {base_dir}")
        return

    if os.name == "nt":
        python_exe = sys.executable
        if python_exe.lower().endswith("python.exe"):
            pythonw_candidate = python_exe[:-10] + "pythonw.exe"
            if os.path.exists(pythonw_candidate):
                python_exe = pythonw_candidate

        desktop_dir = os.path.join(os.path.expanduser("~"), "Desktop")
        old_shortcut = os.path.join(desktop_dir, "Quant Risk Platform.lnk")
        if os.path.exists(old_shortcut):
            try:
                os.remove(old_shortcut)
            except Exception:
                pass

        shortcut_path = os.path.join(desktop_dir, "QuantSphere.lnk")

        ps_script = (
            f'$WshShell = New-Object -comObject WScript.Shell; '
            f'$Shortcut = $WshShell.CreateShortcut("{shortcut_path}"); '
            f'$Shortcut.TargetPath = "{python_exe}"; '
            f'$Shortcut.Arguments = \'"{target_script}"\'; '
            f'$Shortcut.WorkingDirectory = "{base_dir}"; '
            f'$Shortcut.IconLocation = "{ico_path}, 0"; '
            f'$Shortcut.WindowStyle = 1; '
            f'$Shortcut.Description = "QuantSphere Institutional Intelligence"; '
            f'$Shortcut.Save()'
        )

        subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps_script],
            check=True,
        )

        bat_path = os.path.join(base_dir, "Launch_QuantSphere.bat")
        with open(bat_path, "w", encoding="utf-8") as f:
            f.write(f'@echo off\ncd /d "{base_dir}"\nstart "" "{python_exe}" "{target_script}"\n')

        print(f"[OK] Desktop shortcut updated: {shortcut_path}")
        print(f"[OK] Custom QS icon generated: {ico_path}")
    else:
        print("[INFO] Run via: python3 desktop_app.py")


if __name__ == "__main__":
    create_desktop_shortcut()