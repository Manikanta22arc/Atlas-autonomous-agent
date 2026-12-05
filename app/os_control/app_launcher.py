import os
import shutil
import subprocess

LOCAL_APP_PATHS = {
    "vs code": [
        os.path.expandvars(r"%LOCALAPPDATA%\Programs\Microsoft VS Code\Code.exe"),
        r"C:\Program Files\Microsoft VS Code\Code.exe",
    ],
    "vscode": [
        os.path.expandvars(r"%LOCALAPPDATA%\Programs\Microsoft VS Code\Code.exe"),
        r"C:\Program Files\Microsoft VS Code\Code.exe",
    ],
    "code": [
        os.path.expandvars(r"%LOCALAPPDATA%\Programs\Microsoft VS Code\Code.exe"),
        r"C:\Program Files\Microsoft VS Code\Code.exe",
    ],
    "chrome": [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    ],
    "google chrome": [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    ],
    "edge": [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    ],
    "microsoft edge": [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    ],
}

DIRECT_EXECUTABLES = {
    "notepad": "notepad.exe",
    "calculator": "calc.exe",
    "calc": "calc.exe",
    "file explorer": "explorer.exe",
    "explorer": "explorer.exe",
    "terminal": "wt.exe",
    "windows terminal": "wt.exe",
    "cmd": "cmd.exe",
    "powershell": "powershell.exe",
    "task manager": "taskmgr.exe",
    "paint": "mspaint.exe",
    "settings": "ms-settings:",
}


def launch_application(app_name: str) -> str:
    key = app_name.strip().lower()

    # 1. Direct executable / URI (0ms lookup)
    if key in DIRECT_EXECUTABLES:
        target = DIRECT_EXECUTABLES[key]
        if target.endswith(":"):
            os.startfile(target)
        else:
            subprocess.Popen([target], close_fds=True)
        return f"Opened {app_name}."

    # 2. Direct known install path (avoids slow PATH / disk scans)
    for candidate in LOCAL_APP_PATHS.get(key, []):
        if os.path.exists(candidate):
            subprocess.Popen([candidate], close_fds=True)
            return f"Opened {app_name}."

    # 3. Fast PATH lookup
    resolved = shutil.which(key)
    if resolved:
        subprocess.Popen([resolved], close_fds=True)
        return f"Opened {app_name}."

    # 4. Non-blocking Windows shell fallback
    try:
        subprocess.Popen(f'start "" "{app_name}"', shell=True)
        return f"Launched {app_name}."
    except Exception as exc:
        return f"Could not open {app_name}: {exc}"
