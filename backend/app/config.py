from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="AURONEXUS_", env_file=".env", extra="ignore")

    host: str = "127.0.0.1"
    port: int = 8765
    data_dir: Path = Field(default=Path("data"))
    db_filename: str = "auronexus.db"
    log_level: str = "info"

    @property
    def db_path(self) -> Path:
        return self.data_dir / self.db_filename


def get_settings() -> Settings:
    return Settings()
