from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    bot_token: str
    admin_id: int
    database_url: str = "sqlite+aiosqlite:///./kc_esim.db"
    log_level: str = "INFO"
    max_photos_per_ticket: int = 5
    max_photo_mb: int = 8

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

settings = Settings()
