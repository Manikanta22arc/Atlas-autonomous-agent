import os
import subprocess
import webbrowser

APP_MAP = {
    "chrome": ["cmd", "/c", "start", "", "chrome"],
    "google chrome": ["cmd", "/c", "start", "", "chrome"],
    "edge": ["cmd", "/c", "start", "", "msedge"],
    "microsoft edge": ["cmd", "/c", "start", "", "msedge"],
    "msedge": ["cmd", "/c", "start", "", "msedge"],
    "notepad": ["notepad.exe"],
    "calculator": ["calc.exe"],
    "calc": ["calc.exe"],
    "paint": ["mspaint.exe"],
    "cmd": ["cmd", "/c", "start", "cmd"],
    "command prompt": ["cmd", "/c", "start", "cmd"],
    "powershell": ["cmd", "/c", "start", "powershell"],
    "terminal": ["cmd", "/c", "start", "wt"],
    "windows terminal": ["cmd", "/c", "start", "wt"],
    "explorer": ["explorer.exe"],
    "file explorer": ["explorer.exe"],
    "this pc": ["explorer.exe"],
    "task manager": ["cmd", "/c", "start", "", "taskmgr"],
    "settings": ["cmd", "/c", "start", "", "ms-settings:"],
    "vscode": ["cmd", "/c", "start", "", "code"],
    "vs code": ["cmd", "/c", "start", "", "code"],
    "visual studio code": ["cmd", "/c", "start", "", "code"],
}


def launch_application(app_name: str) -> str:
    key = app_name.strip().lower()
    if key.startswith(("http://", "https://", "www.")):
        url = key if key.startswith("http") else f"https://{key}"
        webbrowser.open(url)
        return f"Opened {url} in browser."

    cmd = APP_MAP.get(key)
    if cmd:
        subprocess.Popen(cmd, shell=False)
        return f"Launched {app_name.strip()}."

    # Fallback: ask Windows shell to resolve registered app alias or URI
    try:
        os.startfile(key)
        return f"Opened {app_name.strip()}."
    except OSError:
        subprocess.Popen(["cmd", "/c", "start", "", key], shell=False)
        return f"Attempted to launch {app_name.strip()} via Windows shell."
