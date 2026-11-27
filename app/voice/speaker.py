import pyttsx3

_engine = pyttsx3.init("sapi5")
_voices = _engine.getProperty("voices")
# Select David (male) if available, otherwise default system voice
for v in _voices:
    if "david" in v.name.lower():
        _engine.setProperty("voice", v.id)
        break
_engine.setProperty("rate", 195)   # Crisp, fast Jarvis pacing
_engine.setProperty("volume", 1.0)


def speak(text: str) -> None:
    """Speaks text immediately using local Windows SAPI5 (zero network latency)."""
    if not text:
        return
    print(f"🤖 Atlas: {text}")
    _engine.say(text)
    _engine.runAndWait()