from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "DEFIANT"
    environment: str = "development"
    database_url: str = "sqlite:///./defiant.db"
    secret_key: str = "change-me-in-development-only"
    # Fernet key (urlsafe base64, 32 bytes) used to encrypt sensitive columns at rest.
    data_encryption_key: str = ""
    access_token_minutes: int = 30
    max_failed_logins: int = 5
    lockout_minutes: int = 15
    cors_origins: str = "http://localhost:5173"
    upload_dir: str = "./uploads"
    max_upload_bytes: int = 5 * 1024 * 1024
    seed_demo_data: bool = False

    @property
    def is_production(self) -> bool:
        return self.environment == "production"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    s = Settings()
    if s.is_production and (
        s.secret_key.startswith("change-me") or not s.data_encryption_key
    ):
        raise RuntimeError(
            "SECRET_KEY and DATA_ENCRYPTION_KEY must be set in production"
        )
    return s
