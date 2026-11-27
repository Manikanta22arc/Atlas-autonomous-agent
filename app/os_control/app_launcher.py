import subprocess
import webbrowser

APP_COMMANDS: dict[str, str] = {
    "chrome": "start chrome",
    "google chrome": "start chrome",
    "vs code": "code",
    "vscode": "code",
    "notepad": "notepad.exe",
    "calculator": "calc.exe",
    "powershell": "start powershell",
    "terminal": "start wt",
    "explorer": "explorer.exe",
    "file explorer": "explorer.exe",
    "spotify": "start spotify:",
    "task manager": "taskmgr.exe",
}


def open_application(app_name: str) -> str:
    """Launches a Windows desktop application by friendly name."""
    key = app_name.lower().strip()
    if key in APP_COMMANDS:
        subprocess.Popen(APP_COMMANDS[key], shell=True)
        return f"Opening {app_name}."
    return f"I do not have a launch shortcut configured for {app_name}."


def open_url(url: str) -> str:
    """Opens a web URL in the default Windows browser."""
    target = url if url.startswith(("http://", "https://")) else f"https://{url}"
    webbrowser.open(target)
    return f"Opening {target} in your browser."