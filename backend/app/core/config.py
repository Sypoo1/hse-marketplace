from pathlib import Path
from secrets import token_urlsafe

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="MARKET_")

    database_url: str = Field(
        default="postgresql+asyncpg://market:market@127.0.0.1:5432/market", repr=False
    )
    redis_url: str = Field(default="redis://127.0.0.1:6379/0", repr=False)
    redis_prefix: str = "market"
    jwt_secret: SecretStr = Field(
        default_factory=lambda: SecretStr(token_urlsafe(48)), min_length=32
    )
    access_minutes: int = Field(default=15, ge=1)
    refresh_days: int = Field(default=7, ge=1)
    model_path: Path = ROOT / "recommendations.cbm"
    media_dir: Path = ROOT / "uploads"
    demo: bool = False
    admin_password: SecretStr | None = None
