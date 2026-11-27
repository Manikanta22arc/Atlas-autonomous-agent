import threading
import time
import keyboard
from app.agent.orchestrator import AtlasOrchestrator
from app.voice.listener import listen
from app.voice.speaker import speak

HOTKEY = "ctrl+shift+space"
WAKE_WORDS = ("hey atlas", "atlas", "headless", "at last", "at less", "alice", "adlas")
EXIT_PHRASES = ("exit", "sleep", "go to sleep", "shut down atlas", "goodbye")

_ptt_triggered = threading.Event()


def _on_hotkey() -> None:
    _ptt_triggered.set()


def main() -> None:
    orchestrator = AtlasOrchestrator()
    keyboard.add_hotkey(HOTKEY, _on_hotkey)
    print(f"Atlas Voice Online | Wake word: 'Atlas' | Push-to-Talk: {HOTKEY.upper()}")
    speak("Atlas online.")

    while True:
        ptt_active = _ptt_triggered.is_set()
        if ptt_active:
            _ptt_triggered.clear()
            speak("Listening.")
            command = listen(timeout=6, phrase_time_limit=12)
        else:
            heard = listen(timeout=3, phrase_time_limit=7)
            if not heard or not any(wake in heard for wake in WAKE_WORDS):
                continue

            command = heard
            for wake in sorted(WAKE_WORDS, key=len, reverse=True):
                command = command.replace(wake, "").strip(" ,.")

            if not command:
                speak("Yes?")
                command = listen(timeout=5, phrase_time_limit=10)

        if not command:
            continue

        if any(phrase in command for phrase in EXIT_PHRASES):
            speak("Going offline.")
            break

        t0 = time.perf_counter()
        try:
            reply = orchestrator.handle_command(command, source="voice")
            elapsed = time.perf_counter() - t0
            print(f"Processed in {elapsed:.2f}s")
            speak(reply)
        except Exception as exc:
            print(f"Atlas error: {exc}")
            speak("Error executing command.")


if __name__ == "__main__":
    main()
