import json
import os
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"
SETTINGS_FILE = DATA_DIR / "settings.json"


def _load_json():
    try:
        if SETTINGS_FILE.exists():
            return json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
    except Exception:
        pass
    return {}


def _env(key, default=None):
    v = os.environ.get(key, default)
    if isinstance(v, str):
        v = v.strip().strip("'\"")
    return v


_s = _load_json()
_mt5 = _s.get("mt5", {})
_tg = _s.get("telegram", {})
_app = _s.get("app", {})


class Settings:
    MT5_LOGIN: int = _mt5.get("login") or int(_env("MT5_LOGIN", 0) or 0)
    MT5_PASSWORD: str = _mt5.get("password") or _env("MT5_PASSWORD", "")
    MT5_SERVER: str = _mt5.get("server") or _env("MT5_SERVER", "")

    TELEGRAM_API_ID: int = _tg.get("api_id") or int(_env("TELEGRAM_API_ID", 0) or 0)
    TELEGRAM_API_HASH: str = _tg.get("api_hash") or _env("TELEGRAM_API_HASH", "")
    TELEGRAM_PHONE: str = _tg.get("phone") or _env("TELEGRAM_PHONE", "")

    DEFAULT_LOT_SIZE: float = _app.get("default_lot_size", 0.01)
    MAGIC_NUMBER: int = _app.get("magic_number", 20240101)
    MAX_LOT_SIZE: float = _app.get("max_lot_size", 10.0)
    SLIPPAGE: int = 3


settings = Settings()
