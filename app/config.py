from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Atlas"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.8-flash"

    base_dir: Path = Path(__file__).resolve().parent.parent
    workspace_dir: Path = base_dir / "workspace"
    screenshots_dir: Path = base_dir / "screenshots"

    risky_keywords: tuple[str, ...] = (
        "submit",
        "apply",
        "pay",
        "purchase",
        "checkout",
        "delete",
        "remove",
        "send",
        "transfer",
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
settings.workspace_dir.mkdir(parents=True, exist_ok=True)
settings.screenshots_dir.mkdir(parents=True, exist_ok=True)