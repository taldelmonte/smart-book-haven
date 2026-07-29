from functools import lru_cache
from pathlib import Path

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_BACKEND_DIR = Path(__file__).parent
_ENV_FILE = _BACKEND_DIR / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(_ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    db_connection_string: str | None = None
    db_server: str | None = None
    db_name: str | None = None
    db_user: str | None = None
    db_password: str | None = None
    db_driver: str = "ODBC Driver 17 for SQL Server"
    db_trust_server_certificate: bool = True
    jwt_secret: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "qwen2.5:1.5b"
    ollama_timeout_seconds: int = 120
    cloudinary_cloud_name: str | None = None
    cloudinary_api_key: str | None = None
    cloudinary_api_secret: str | None = None
    cloudinary_upload_folder: str = "smart-book-haven/covers"

    @model_validator(mode="after")
    def validate_database_config(self) -> "Settings":
        if self.db_connection_string:
            return self

        missing = [
            name
            for name, value in (
                ("DB_SERVER", self.db_server),
                ("DB_NAME", self.db_name),
                ("DB_USER", self.db_user),
                ("DB_PASSWORD", self.db_password),
            )
            if not value
        ]
        if missing:
            raise ValueError(
                "Database configuration incomplete. Set DB_CONNECTION_STRING or provide: "
                + ", ".join(missing)
            )
        return self

    def get_connection_string(self) -> str:
        if self.db_connection_string:
            return self.db_connection_string

        trust = "yes" if self.db_trust_server_certificate else "no"
        return (
            f"Driver={{{self.db_driver}}};"
            f"Server={self.db_server};"
            f"Database={self.db_name};"
            f"Uid={self.db_user};"
            f"Pwd={self.db_password};"
            f"TrustServerCertificate={trust};"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
