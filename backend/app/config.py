"""Application configuration settings - all values loaded from .env file"""

from functools import lru_cache
from pydantic_settings import BaseSettings
from pydantic import ConfigDict, field_validator


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""
    model_config = ConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )
    
    # Database (Required - get from Supabase dashboard)
    database_url: str
    database_url_sync: str | None = None  # Optional - only needed for sync operations
    
    # MiniMax / LLM (Required - get from platform.minimax.io)
    minimax_api_key: str = "your_minimax_api_key_here"
    
    # MiniMax Settings (Optional - defaults shown)
    minimax_api_base: str = "https://api.minimax.io/v1"
    minimax_model: str = "MiniMax-M3"
    minimax_max_tokens: int = 4000
    minimax_temperature: float = 0.7
    minimax_group_id: str | None = None
    
    # Application (Optional - defaults shown)
    app_env: str = "development"
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    debug: bool = True

    @field_validator("debug", mode="before")
    @classmethod
    def normalize_debug(cls, value: object) -> object:
        """Accept common non-boolean DEBUG values used in CI/CD environments."""
        if isinstance(value, str):
            normalized = value.strip().lower()
            if normalized in {"release", "prod", "production", "off"}:
                return False
            if normalized in {"dev", "development", "on"}:
                return True
        return value
    
    # File Upload (Optional - defaults shown)
    max_file_size_mb: int = 10
    upload_dir: str = "./uploads"
    
    # CORS (Optional - defaults shown)
    allowed_origins: str = "http://localhost:3000,http://127.0.0.1:3000,https://ai-hiring-intelligence-steel.vercel.app"

    # Queue / Worker (Phase 3)
    upstash_redis_rest_url: str | None = None
    upstash_redis_rest_token: str | None = None
    health_check_token: str | None = None
    worker_task_timeout_seconds: int = 180
    worker_max_attempts: int = 3
    task_retention_days: int = 7

    # Resume storage (Phase 4)
    resume_storage_endpoint_url: str | None = None
    resume_storage_bucket: str | None = None
    resume_storage_access_key_id: str | None = None
    resume_storage_secret_access_key: str | None = None
    resume_storage_region: str = "us-east-1"
    resume_storage_force_path_style: bool = True
    
    # Supabase Auth (Phase 5)
    supabase_url: str | None = None
    supabase_anon_key: str | None = None

    # Backward-compatible aliases for older OpenAI-based code paths.
    @property
    def openai_api_key(self) -> str:
        return self.minimax_api_key

    @property
    def openai_api_base(self) -> str:
        return self.minimax_api_base

    @property
    def openai_model(self) -> str:
        return self.minimax_model

    @property
    def openai_max_tokens(self) -> int:
        return self.minimax_max_tokens

    @property
    def openai_temperature(self) -> float:
        return self.minimax_temperature
    
    @property
    def max_file_size_bytes(self) -> int:
        return self.max_file_size_mb * 1024 * 1024
    
    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.allowed_origins.split(",")]
    

@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance"""
    return Settings()
