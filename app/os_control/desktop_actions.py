import webbrowser
from datetime import datetime
import pyautogui
import pywhatkit
from app.config import settings


def adjust_volume(action: str) -> str:
    """Adjusts Windows master audio volume."""
    cmd = action.lower().strip()
    if cmd in {"up", "increase"}:
        for _ in range(5):
            pyautogui.press("volumeup")
        return "Volume increased."
    if cmd in {"down", "decrease"}:
        for _ in range(5):
            pyautogui.press("volumedown")
        return "Volume decreased."
    if cmd == "mute":
        pyautogui.press("volumemute")
        return "Audio mute toggled."
    return "Unsupported volume action."


def capture_desktop_screenshot() -> str:
    """Saves a full desktop screenshot into the sandboxed workspace."""
    filename = f"desktop_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
    target = settings.workspace_dir / filename
    pyautogui.screenshot().save(str(target))
    return f"Desktop screenshot saved as {filename}."


def play_youtube(topic: str) -> str:
    """Searches and plays the top matching video on YouTube."""
    pywhatkit.playonyt(topic)
    return f"Playing {topic} on YouTube."


def search_google(query: str) -> str:
    """Opens a Google search query in the default browser."""
    webbrowser.open(f"https://www.google.com/search?q={query}")
    return f"Searching Google for {query}."