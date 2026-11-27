import time
from google import genai
from google.genai import types
from google.genai.errors import APIError
from app.config import settings

FALLBACK_MODELS = (
    "gemini-3.8-flash",
    "gemini-3.5-flash",
    "gemini-3.5-flash-lite",
)


class ResilientGeminiClient:
    def __init__(self) -> None:
        if not settings.gemini_api_key or "paste_your" in settings.gemini_api_key:
            raise ValueError("Set a valid GEMINI_API_KEY inside .env before starting Atlas.")
        self.client = genai.Client(api_key=settings.gemini_api_key)
        ordered = [settings.gemini_model, *FALLBACK_MODELS]
        self.models = list(dict.fromkeys(ordered))

    def generate(
        self,
        contents: list | str,
        system_instruction: str,
        tools: list[types.Tool] | None = None,
        temperature: float = 0.2,
        disable_thinking: bool = False,
    ) -> types.GenerateContentResponse:
        config_kwargs: dict = {
            "system_instruction": system_instruction,
            "temperature": temperature,
        }
        if tools:
            config_kwargs["tools"] = tools

        config = types.GenerateContentConfig(**config_kwargs)
        last_exc: Exception | None = None

        for model_name in self.models:
            for attempt in range(2):
                try:
                    return self.client.models.generate_content(
                        model=model_name,
                        contents=contents,
                        config=config,
                    )
                except APIError as exc:
                    last_exc = exc
                    if exc.code in {429, 500, 502, 503, 504}:
                        wait = 1.0 * (attempt + 1)
                        print(f"⏳ {model_name} busy ({exc.code}), retrying in {wait:.1f}s...")
                        time.sleep(wait)
                        continue
                    if exc.code == 404:
                        print(f"↪️ {model_name} unavailable (404), switching to next fallback...")
                        break
                    raise

        raise RuntimeError(f"All Gemini models unavailable after retries: {last_exc}")
