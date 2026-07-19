from pydantic_settings import BaseSettings, SettingsConfigDict

from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    SECRET_KEY: str
    DEBUG: bool = False
    BASE_URL: str = "http://127.0.0.1:8000"

    DB_USERNAME: str
    DB_PASSWORD: str
    DB_HOST: str
    DB_PORT: str
    DB_NAME: str

    MAIL_SERVER: str
    MAIL_PORT: str
    MAIL_USERNAME: str
    MAIL_PASSWORD: str

    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 1
    ROTATE_REFRESH_TOKEN: bool = True
    ALGORITHM: str = "HS256"

    MAX_FILE_SIZE: int = 5 * 1024 * 1024
    ALLOWED_CONTENT_TYPES: dict[str, str] = {
        "image/jpeg": ".jpg",
        "image/png": ".png",
        "image/webp": ".webp",
    }

    S3_ENDPOINT_URL: str
    S3_ACCESS_KEY: str
    S3_SECRET_KEY: str
    S3_BUCKET_NAME: str
    S3_REGION: str | None = None


settings = Settings()