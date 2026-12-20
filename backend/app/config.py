"""Application configuration loaded from environment variables."""

from functools import lru_cache
import os
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent
_DEFAULT_DB_PATH = Path("/tmp/eduflix.db") if os.environ.get("VERCEL") else (BASE_DIR / "eduflix.db")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(str(BASE_DIR / ".env"), str(BASE_DIR.parent / ".env")),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "EDUFLIX AI"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.8-flash"

    youtube_api_key: str = ""

    google_cse_api_key: str = ""
    google_cse_cx: str = ""

    database_url: str = f"sqlite:///{_DEFAULT_DB_PATH.as_posix()}"

    # Initial configurable relevance weights (sum to 1.0)
    weight_semantic_relevance: float = 0.35
    weight_educational_coverage: float = 0.25
    weight_explanation_quality: float = 0.20
    weight_source_credibility: float = 0.10
    weight_content_uniqueness: float = 0.10

    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    @property
    def has_gemini(self) -> bool:
        return bool(self.gemini_api_key and self.gemini_api_key.strip())

    @property
    def has_youtube(self) -> bool:
        return bool(self.youtube_api_key and self.youtube_api_key.strip())

    @property
    def has_web_search(self) -> bool:
        return bool(
            self.google_cse_api_key
            and self.google_cse_api_key.strip()
            and self.google_cse_cx
            and self.google_cse_cx.strip()
        )

    @property
    def scoring_weights(self) -> dict[str, float]:
        return {
            "semantic_relevance": self.weight_semantic_relevance,
            "educational_coverage": self.weight_educational_coverage,
            "explanation_quality": self.weight_explanation_quality,
            "source_credibility": self.weight_source_credibility,
            "content_uniqueness": self.weight_content_uniqueness,
        }

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
