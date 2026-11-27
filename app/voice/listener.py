import io
import speech_recognition as sr
from faster_whisper import WhisperModel

# Loads once at startup (~75MB, runs locally on CPU in ~0.25s)
_whisper = WhisperModel("tiny.en", device="cpu", compute_type="int8")

_recognizer = sr.Recognizer()
_recognizer.pause_threshold = 0.4
_recognizer.non_speaking_duration = 0.3
_recognizer.dynamic_energy_threshold = False
_calibrated = False


def listen(timeout: int = 4, phrase_time_limit: int = 7) -> str:
    """Captures mic audio and transcribes locally via faster-whisper."""
    global _calibrated
    with sr.Microphone(sample_rate=16000) as source:
        if not _calibrated:
            _recognizer.adjust_for_ambient_noise(source, duration=0.4)
            _calibrated = True
        try:
            audio = _recognizer.listen(
                source, timeout=timeout, phrase_time_limit=phrase_time_limit
            )
            wav_bytes = io.BytesIO(audio.get_wav_data())
            segments, _ = _whisper.transcribe(
                wav_bytes,
                beam_size=1,
                language="en",
                vad_filter=True,
                initial_prompt="Atlas, open Chrome, VS Code, Spotify, system status, volume up, mute.",
            )
            transcript = " ".join(seg.text for seg in segments).lower().strip(" .,!?")
            if transcript:
                print(f"🎤 You: {transcript}")
            return transcript
        except sr.WaitTimeoutError:
            return ""
        except Exception as exc:
            print(f"⚠️ Mic/STT error: {exc}")
            return ""