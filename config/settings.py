from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    deepseek_api_key: str = ""
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_model: str = "deepseek-chat"

    cache_ttl_realtime: int = 30
    cache_ttl_after_hours: int = 3600
    cache_ttl_fundamental: int = 21600

    alert_check_interval: int = 30
    max_tool_rounds: int = 5
    tool_timeout: int = 30

    class Config:
        env_file = ".env"


@lru_cache
def get_settings() -> Settings:
    return Settings()
