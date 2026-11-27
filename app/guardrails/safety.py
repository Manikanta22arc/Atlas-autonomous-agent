from app.config import settings
from app.voice.listener import listen
from app.voice.speaker import speak


def is_risky_action(action_description: str) -> bool:
    """Checks if an action involves destructive, financial, or submission keywords."""
    lowered = action_description.lower()
    return any(keyword in lowered for keyword in settings.risky_keywords)


def request_approval(action_description: str, mode: str = "cli") -> bool:
    """Requests explicit approval via voice or terminal depending on execution source."""
    if mode == "voice":
        speak(f"Confirmation required before I {action_description}. Should I proceed?")
        reply = listen(timeout=6, phrase_time_limit=6)
        approved = any(w in reply for w in ("yes", "yeah", "proceed", "confirm", "go ahead", "do it"))
        if not approved:
            speak("Action cancelled.")
        return approved

    answer = input(f"\n[GUARDRAIL] Confirm before I {action_description}? (y/n): ").strip().lower()
    return answer in {"y", "yes"}
