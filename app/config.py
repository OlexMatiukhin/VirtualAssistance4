from pydantic_settings import BaseSettings
from typing import Optional

from pathlib import Path
from pydantic_settings import BaseSettings

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    openweather_api_key: str
    openweather_base_url: str = "https://api.openweathermap.org"
    openweather_units: str = "metric"
    openweather_lang: str = "ua"
    telegram_bot_token: str
    exchangerate_api_key: str
    exchangerate_base_url: str = "https://v6.exchangerate-api.com"

    model_config = {
        "env_file": str(BASE_DIR / ".env"),
        "env_file_encoding": "utf-8",
        "extra": "ignore",
    }


settings = Settings()