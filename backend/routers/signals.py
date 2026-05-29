from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from beanie import PydanticObjectId
from models import Signal, Channel, User
from auth import require_subscription
from signal_parser import parse_signal
from trade_manager import execute_signal
from websocket_manager import ws_manager
from pydantic import BaseModel
from typing import Optional

router = APIRouter(prefix="/signals", tags=["signals"])


class SignalOut(BaseModel):
    id: str
    channel_id: Optional[str] = None
    symbol: Optional[str]
    action: Optional[str]
    entry_price: Optional[float]
    sl: Optional[float]
    tp1: Optional[float]
    tp2: Optional[float]
    tp3: Optional[float]
    tp4: Optional[float]
    tp5: Optional[float]
    raw_text: str
    parsed_ok: bool
    status: str
    received_at: str


class ManualSignalIn(BaseModel):
    raw_text: str
    channel_id: Optional[str] = None
    auto_execute: bool = True


def _to_out(s: Signal) -> SignalOut:
    return SignalOut(
        id=str(s.id),
        channel_id=str(s.channel_id) if s.channel_id else None,
        symbol=s.symbol, action=s.action,
        entry_price=s.entry_price, sl=s.sl,
        tp1=s.tp1, tp2=s.tp2, tp3=s.tp3, tp4=s.tp4, tp5=s.tp5,
        raw_text=s.raw_text, parsed_ok=s.parsed_ok, status=s.status,
        received_at=s.received_at.isoformat() if s.received_at else "",
    )


@router.get("/", response_model=list[SignalOut])
async def list_signals(
    limit: int = 50,
    channel_id: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    user: User = Depends(require_subscription),
):
    query = Signal.find()

    if not user.is_admin:
        channels = await Channel.find(Channel.user_id == user.id).to_list()
        channel_ids = [c.id for c in channels]
        query = query.find({"channel_id": {"$in": channel_ids}})

    if channel_id:
        try:
            cid = PydanticObjectId(channel_id)
            query = query.find(Signal.channel_id == cid)
        except Exception:
            pass

    if start_date:
        try:
            sd = datetime.fromisoformat(start_date)
            query = query.find(Signal.received_at >= sd)
        except ValueError:
            pass

    if end_date:
        try:
            ed = datetime.fromisoformat(end_date)
            query = query.find(Signal.received_at <= ed)
        except ValueError:
            pass

    signals = await query.sort(-Signal.received_at).limit(limit).to_list()
    return [_to_out(s) for s in signals]


@router.post("/manual")
async def manual_signal(body: ManualSignalIn, user: User = Depends(require_subscription)):
    channel_oid = None
    if body.channel_id:
        try:
            channel_oid = PydanticObjectId(body.channel_id)
        except Exception:
            pass

    parsed = parse_signal(body.raw_text)
    signal = Signal(
        channel_id=channel_oid,
        user_id=user.id,
        raw_text=body.raw_text,
        symbol=parsed.symbol, action=parsed.action,
        entry_price=parsed.entry_price, sl=parsed.sl,
        tp1=parsed.tp1, tp2=parsed.tp2, tp3=parsed.tp3,
        tp4=parsed.tp4, tp5=parsed.tp5,
        parsed_ok=parsed.parsed_ok, status="pending",
    )
    await signal.insert()

    await ws_manager.broadcast("new_signal", {
        "id": str(signal.id), "symbol": signal.symbol,
        "action": signal.action, "status": signal.status,
    })

    if body.auto_execute and parsed.parsed_ok:
        result = await execute_signal(str(signal.id))
        if result.get("needs_sl"):
            await ws_manager.broadcast("signal_needs_sl", {
                "id": str(signal.id), "symbol": signal.symbol,
                "action": signal.action, "entry_price": signal.entry_price,
                "raw_text": body.raw_text[:120],
            })
        else:
            await ws_manager.broadcast("signal_executed", {"id": str(signal.id), **result})

    return {"id": str(signal.id), "parsed": parsed.parsed_ok,
            "symbol": parsed.symbol, "action": parsed.action}


@router.post("/{signal_id}/execute")
async def execute_signal_endpoint(signal_id: str, user: User = Depends(require_subscription)):
    result = await execute_signal(signal_id)
    await ws_manager.broadcast("signal_executed", {"id": signal_id, **result})
    return result


class SetSLIn(BaseModel):
    sl_points: float


@router.post("/{signal_id}/set-sl")
async def set_signal_sl(signal_id: str, body: SetSLIn, user: User = Depends(require_subscription)):
    try:
        oid = PydanticObjectId(signal_id)
    except Exception:
        raise HTTPException(400, "Invalid signal ID")

    signal = await Signal.get(oid)
    if not signal:
        raise HTTPException(404, "Signal not found")

    if signal.sl is None:
        if not signal.entry_price:
            raise HTTPException(400, "Signal has no entry price to calculate SL from")
        if signal.action == "BUY":
            signal.sl = round(signal.entry_price - body.sl_points, 2)
        else:
            signal.sl = round(signal.entry_price + body.sl_points, 2)
        signal.status = "pending"
        await signal.save()

    result = await execute_signal(signal_id)
    await ws_manager.broadcast("signal_executed", {"id": signal_id, **result})
    return result
