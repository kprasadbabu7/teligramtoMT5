from beanie import Document, PydanticObjectId
from pydantic import Field
from typing import Optional
from datetime import datetime


class User(Document):
    email: str
    hashed_password: str
    name: str
    is_active: bool = True
    is_admin: bool = False
    created_at: datetime = Field(default_factory=datetime.utcnow)

    class Settings:
        name = "users"


class Package(Document):
    name: str
    description: str = ""
    days: int
    price: float = 0.0
    is_active: bool = True
    created_at: datetime = Field(default_factory=datetime.utcnow)

    class Settings:
        name = "packages"


class Subscription(Document):
    user_id: PydanticObjectId
    package_id: PydanticObjectId
    package_name: str = ""
    start_date: datetime
    end_date: datetime
    status: str = "active"   # active | expired | cancelled
    activated_by: Optional[PydanticObjectId] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)

    class Settings:
        name = "subscriptions"


class Channel(Document):
    user_id: Optional[PydanticObjectId] = None
    name: str
    telegram_id: str
    username: str = ""
    is_active: bool = True
    lot_size: float = 0.01
    risk_percent: float = 1.0
    use_tp1_only: bool = False
    max_trades: int = 5
    allowed_symbols: str = ""
    symbol_overrides: str = ""
    trailing_sl: bool = False
    kw_entry: str = ""
    kw_tp1: str = ""
    kw_tp2: str = ""
    kw_tp3: str = ""
    kw_tp4: str = ""
    kw_tp5: str = ""
    kw_sl: str = ""
    created_at: datetime = Field(default_factory=datetime.utcnow)

    class Settings:
        name = "channels"


class Signal(Document):
    channel_id: Optional[PydanticObjectId] = None
    user_id: Optional[PydanticObjectId] = None
    raw_text: str
    symbol: Optional[str] = None
    action: Optional[str] = None
    entry_price: Optional[float] = None
    sl: Optional[float] = None
    tp1: Optional[float] = None
    tp2: Optional[float] = None
    tp3: Optional[float] = None
    tp4: Optional[float] = None
    tp5: Optional[float] = None
    parsed_ok: bool = False
    status: str = "pending"
    error_msg: Optional[str] = None
    received_at: datetime = Field(default_factory=datetime.utcnow)

    class Settings:
        name = "signals"


class Trade(Document):
    signal_id: Optional[PydanticObjectId] = None
    channel_id: Optional[PydanticObjectId] = None   # stored directly for fast filtering
    user_id: Optional[PydanticObjectId] = None
    mt5_ticket: Optional[int] = None
    symbol: str
    action: str
    lot_size: float
    entry_price: float
    sl: Optional[float] = None
    tp: Optional[float] = None
    tp_level: int = 1
    close_price: Optional[float] = None
    profit: Optional[float] = None
    status: str = "open"
    error_msg: Optional[str] = None
    opened_at: datetime = Field(default_factory=datetime.utcnow)
    closed_at: Optional[datetime] = None

    class Settings:
        name = "trades"


class AppSettings(Document):
    key: str
    value: str
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    class Settings:
        name = "app_settings"
