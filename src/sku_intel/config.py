from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="SKU_INTEL_", env_file=".env", extra="ignore")

    database_url: str = Field(
        default="postgresql+psycopg://sku_intel:sku_intel@127.0.0.1:5432/sku_intel",
        description="SQLAlchemy URL (use postgresql+psycopg for psycopg3)",
    )
    data_dir: Path = Field(default=Path("./data"))
    raw_html_subdir: str = "raw_html"
    user_agent: str = Field(
        default="SKUIntelBot/0.1 (+https://example.com/bot; contact@example.com)",
    )
    http_timeout_s: float = 30.0
    http_delay_s: float = 0.5


def get_settings() -> Settings:
    return Settings()
