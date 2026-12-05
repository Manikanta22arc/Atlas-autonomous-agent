import time
from google import genai
from google.genai import types
from app.config import settings


class ResilientGeminiClient:
    def __init__(self) -> None:
        self.client = genai.Client(
            api_key=settings.gemini_api_key,
            http_options=types.HttpOptions(timeout=20000),
        )
        primary = settings.gemini_model or "gemini-3.8-flash"
        fallbacks = ["gemini-3.8-flash", "gemini-3.5-flash", "gemini-3.5-flash-lite"]
        self.models = [primary] + [m for m in fallbacks if m != primary]

    def generate(
        self,
        prompt: str = "",
        system_instruction: str = "",
        contents=None,
        tools=None,
        temperature: float = 0.2,
        **kwargs,
    ):
        last_err = None
        payload = contents if contents is not None else prompt
        config = types.GenerateContentConfig(
            system_instruction=system_instruction or None,
            temperature=temperature,
            tools=tools or None,
        )
        for model_name in self.models:
            for attempt in range(2):
                try:
                    return self.client.models.generate_content(
                        model=model_name,
                        contents=payload,
                        config=config,
                    )
                except Exception as exc:
                    last_err = exc
                    msg = str(exc)
                    if "429" in msg or "503" in msg or "RESOURCE_EXHAUSTED" in msg:
                        time.sleep(0.5 * (attempt + 1))
                        continue
                    break
        raise RuntimeError(f"All Gemini models failed: {last_err}")
