from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


def find_env_file() -> Path | None:
    for directory in Path(__file__).resolve().parents:
        candidate = directory / ".env"
        if candidate.is_file():
            return candidate
    return None


class Settings(BaseSettings):
    upstage_api_key: str
    timely_api_key: str | None = None

    model_config = SettingsConfigDict(env_file=find_env_file(), extra="ignore")
