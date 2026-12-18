"""Application settings loaded from environment variables."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration for the API, worker and migration tooling."""

    database_url: str = (
        "postgresql+asyncpg://englishlab_user:dev@postgres:5432/englishlab"
    )
    redis_url: str = "redis://redis:6379/0"

    minio_endpoint: str = "minio:9000"
    minio_user: str = "minioadmin"
    minio_password: str = "minioadmin"
    minio_bucket_audio: str = "speaking-recordings"
    minio_bucket_content: str = "exercise-content"
    minio_secure: bool = False

    jwt_secret_key: str = "dev-secret-change-in-production"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 7

    # AI provider: rules | online | offline | hybrid
    ai_provider: str = "rules"
    claude_api_key: str = ""
    ollama_url: str = "http://ollama:11434"

    whisper_service_url: str = "http://whisper:9000"
    whisper_model: str = "base"
    languagetool_url: str = "http://languagetool:8010"

    environment: str = "production"
    frontend_url: str = "http://localhost"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


@lru_cache()
def get_settings() -> Settings:
    return Settings()
