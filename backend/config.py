from pydantic_settings import BaseSettings
from pydantic import field_validator
from typing import Optional


def _strip_quotes(v):
    """Remove surrounding single or double quotes that users sometimes type in .env files."""
    if isinstance(v, str):
        v = v.strip()
        if (v.startswith("'") and v.endswith("'")) or (v.startswith('"') and v.endswith('"')):
            v = v[1:-1]
    return v


class Settings(BaseSettings):
    TELEGRAM_API_ID: Optional[int] = None
    TELEGRAM_API_HASH: str = ""
    TELEGRAM_PHONE: str = ""

    MT5_LOGIN: Optional[int] = None
    MT5_PASSWORD: str = ""
    MT5_SERVER: str = ""

    MONGODB_URL: str = "mongodb://localhost:27017"
    MONGODB_DB_NAME: str = "tg_mt5_copier"
    JWT_SECRET_KEY: str = "change_this_secret_32chars_minimum!"
    JWT_EXPIRE_MINUTES: int = 10080   # 7 days
    ADMIN_EMAIL: str = "admin@admin.com"
    ADMIN_PASSWORD: str = "admin123"
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    DEFAULT_LOT_SIZE: float = 0.01
    DEFAULT_RISK_PERCENT: float = 1.0
    MAX_LOT_SIZE: float = 1.0
    SLIPPAGE: int = 3
    MAGIC_NUMBER: int = 20240101

    @field_validator("TELEGRAM_API_ID", "MT5_LOGIN", mode="before")
    @classmethod
    def parse_optional_int(cls, v):
        if v in (None, "", "your_api_id_here", "your_mt5_account_number"):
            return None
        v = _strip_quotes(str(v))
        return int(v)

    @field_validator(
        "TELEGRAM_API_HASH", "TELEGRAM_PHONE", "MT5_PASSWORD", "MT5_SERVER",
        "MONGODB_URL", "JWT_SECRET_KEY", "ADMIN_EMAIL", "ADMIN_PASSWORD",
        mode="before"
    )
    @classmethod
    def strip_string_quotes(cls, v):
        return _strip_quotes(v) if v else v

    class Config:
        env_file = ".env"


settings = Settings()
