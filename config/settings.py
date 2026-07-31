from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    bot_token: str
    admin_ids: str = ""
    support_username: str = "support"

    platega_merchant_id: str = ""
    platega_secret: str = ""
    platega_return_url: str = "https://t.me/"
    platega_failed_url: str = "https://t.me/"

    steam_api_url: str = ""
    steam_api_key: str = ""

    webhook_host: str = "0.0.0.0"
    webhook_port: int = 8080
    webhook_path: str = "/platega/callback"
    public_webhook_url: str = ""

    database_url: str = "sqlite+aiosqlite:///./steam_bot.db"

    default_commission_percent: float = 5.0
    default_min_amount: float = 100.0
    default_max_amount: float = 50000.0
    default_currency: str = "RUB"

    log_level: str = "INFO"
    log_file: str = "logs/bot.log"

    payment_poll_interval: int = Field(default=30, description="Seconds between payment status checks")

    @property
    def admin_id_list(self) -> list[int]:
        if not self.admin_ids.strip():
            return []
        return [int(item.strip()) for item in self.admin_ids.split(",") if item.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
