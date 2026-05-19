from fastapi import APIRouter, HTTPException, Depends
from beanie import PydanticObjectId
from models import Channel
from auth import get_current_user, require_subscription
from models import User
from pydantic import BaseModel
from typing import Optional

router = APIRouter(prefix="/channels", tags=["channels"])


class ChannelCreate(BaseModel):
    name: str
    telegram_id: str
    username: Optional[str] = ""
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


class ChannelOut(BaseModel):
    id: str
    name: str
    telegram_id: str
    username: str
    lot_size: float
    risk_percent: float
    use_tp1_only: bool
    max_trades: int
    allowed_symbols: str
    symbol_overrides: str
    trailing_sl: bool
    kw_entry: str
    kw_tp1: str
    kw_tp2: str
    kw_tp3: str
    kw_tp4: str
    kw_tp5: str
    kw_sl: str
    is_active: bool


def _to_out(ch: Channel) -> ChannelOut:
    return ChannelOut(
        id=str(ch.id), name=ch.name, telegram_id=ch.telegram_id,
        username=ch.username or "", lot_size=ch.lot_size,
        risk_percent=ch.risk_percent, use_tp1_only=ch.use_tp1_only,
        max_trades=ch.max_trades, allowed_symbols=ch.allowed_symbols or "",
        symbol_overrides=ch.symbol_overrides or "", trailing_sl=ch.trailing_sl or False,
        kw_entry=ch.kw_entry or "", kw_tp1=ch.kw_tp1 or "", kw_tp2=ch.kw_tp2 or "",
        kw_tp3=ch.kw_tp3 or "", kw_tp4=ch.kw_tp4 or "", kw_tp5=ch.kw_tp5 or "",
        kw_sl=ch.kw_sl or "", is_active=ch.is_active,
    )


@router.get("/", response_model=list[ChannelOut])
async def list_channels(user: User = Depends(require_subscription)):
    if user.is_admin:
        channels = await Channel.find_all().to_list()
    else:
        channels = await Channel.find(Channel.user_id == user.id).to_list()
    return [_to_out(ch) for ch in channels]


@router.post("/", response_model=ChannelOut, status_code=201)
async def create_channel(body: ChannelCreate, user: User = Depends(require_subscription)):
    tid = body.telegram_id.strip().strip("'\"").lstrip("@")
    if not tid:
        raise HTTPException(status_code=422, detail="telegram_id is required")

    existing = await Channel.find_one(Channel.telegram_id == tid)
    if existing:
        raise HTTPException(status_code=400, detail="Channel already exists")

    ch = Channel(
        user_id=user.id,
        name=body.name, telegram_id=tid, username=body.username or tid,
        lot_size=body.lot_size, risk_percent=body.risk_percent,
        use_tp1_only=body.use_tp1_only, max_trades=body.max_trades,
        allowed_symbols=body.allowed_symbols, symbol_overrides=body.symbol_overrides,
        trailing_sl=body.trailing_sl,
        kw_entry=body.kw_entry, kw_tp1=body.kw_tp1, kw_tp2=body.kw_tp2,
        kw_tp3=body.kw_tp3, kw_tp4=body.kw_tp4, kw_tp5=body.kw_tp5,
        kw_sl=body.kw_sl, is_active=True,
    )
    await ch.insert()

    from telegram_service import telegram_service
    telegram_service._monitored_channels.add(tid)
    if body.username:
        telegram_service._monitored_channels.add(body.username.lstrip("@"))

    return _to_out(ch)


@router.patch("/{channel_id}", response_model=ChannelOut)
async def update_channel(channel_id: str, body: ChannelCreate, user: User = Depends(require_subscription)):
    ch = await Channel.get(channel_id)
    if not ch:
        raise HTTPException(status_code=404, detail="Channel not found")
    if not user.is_admin and ch.user_id != user.id:
        raise HTTPException(status_code=403, detail="Not your channel")
    for k, v in body.model_dump().items():
        setattr(ch, k, v)
    await ch.save()
    return _to_out(ch)


@router.delete("/{channel_id}")
async def delete_channel(channel_id: str, user: User = Depends(require_subscription)):
    ch = await Channel.get(channel_id)
    if not ch:
        raise HTTPException(status_code=404, detail="Channel not found")
    if not user.is_admin and ch.user_id != user.id:
        raise HTTPException(status_code=403, detail="Not your channel")
    await ch.delete()
    return {"ok": True}


@router.post("/{channel_id}/toggle")
async def toggle_channel(channel_id: str, user: User = Depends(require_subscription)):
    ch = await Channel.get(channel_id)
    if not ch:
        raise HTTPException(status_code=404, detail="Channel not found")
    if not user.is_admin and ch.user_id != user.id:
        raise HTTPException(status_code=403, detail="Not your channel")
    ch.is_active = not ch.is_active
    await ch.save()

    from telegram_service import telegram_service
    if ch.is_active:
        telegram_service._monitored_channels.add(ch.telegram_id)
        if ch.username:
            telegram_service._monitored_channels.add(ch.username.lstrip("@"))
    else:
        telegram_service._monitored_channels.discard(ch.telegram_id)
        if ch.username:
            telegram_service._monitored_channels.discard(ch.username.lstrip("@"))

    return {"is_active": ch.is_active}
