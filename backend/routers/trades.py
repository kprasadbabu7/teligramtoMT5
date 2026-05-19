from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from beanie import PydanticObjectId
from beanie.operators import In
from models import Trade, Channel, User
from auth import require_subscription
from pydantic import BaseModel
from typing import Optional

router = APIRouter(prefix="/trades", tags=["trades"])


class TradeOut(BaseModel):
    id: str
    signal_id: Optional[str]
    channel_id: Optional[str]
    mt5_ticket: Optional[int]
    symbol: str
    action: str
    lot_size: float
    entry_price: float
    sl: Optional[float]
    tp: Optional[float]
    tp_level: int
    close_price: Optional[float]
    profit: Optional[float]
    status: str
    error_msg: Optional[str]
    opened_at: str
    closed_at: Optional[str]


def _to_out(t: Trade) -> TradeOut:
    return TradeOut(
        id=str(t.id),
        signal_id=str(t.signal_id) if t.signal_id else None,
        channel_id=str(t.channel_id) if t.channel_id else None,
        mt5_ticket=t.mt5_ticket,
        symbol=t.symbol, action=t.action,
        lot_size=t.lot_size, entry_price=t.entry_price,
        sl=t.sl, tp=t.tp, tp_level=t.tp_level,
        close_price=t.close_price, profit=t.profit,
        status=t.status, error_msg=t.error_msg,
        opened_at=t.opened_at.isoformat() if t.opened_at else "",
        closed_at=t.closed_at.isoformat() if t.closed_at else None,
    )


@router.get("/", response_model=list[TradeOut])
async def list_trades(
    limit: int = 100,
    status: Optional[str] = None,
    channel_id: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    user: User = Depends(require_subscription),
):
    query = Trade.find()

    if not user.is_admin:
        channels = await Channel.find(Channel.user_id == user.id).to_list()
        channel_ids = [c.id for c in channels]
        query = query.find({"channel_id": {"$in": channel_ids}})

    if channel_id:
        try:
            cid = PydanticObjectId(channel_id)
            query = query.find(Trade.channel_id == cid)
        except Exception:
            pass

    if status:
        query = query.find(Trade.status == status)

    if start_date:
        try:
            sd = datetime.fromisoformat(start_date)
            query = query.find(Trade.opened_at >= sd)
        except ValueError:
            pass

    if end_date:
        try:
            ed = datetime.fromisoformat(end_date)
            query = query.find(Trade.opened_at <= ed)
        except ValueError:
            pass

    trades = await query.sort(-Trade.opened_at).limit(limit).to_list()
    return [_to_out(t) for t in trades]


@router.post("/{trade_id}/close")
async def close_trade(trade_id: str, user: User = Depends(require_subscription)):
    trade = await Trade.get(trade_id)
    if not trade:
        raise HTTPException(status_code=404, detail="Trade not found")
    if trade.status != "open":
        raise HTTPException(status_code=400, detail=f"Trade is already {trade.status}")
    if not trade.mt5_ticket:
        raise HTTPException(status_code=400, detail="No MT5 ticket for this trade")

    from mt5_service import mt5_service
    from websocket_manager import ws_manager

    close_result = mt5_service.close_trade(
        ticket=trade.mt5_ticket,
        symbol=trade.symbol,
        action=trade.action,
        lot_size=trade.lot_size,
    )

    if close_result["success"]:
        trade.status = "closed"
        trade.closed_at = datetime.utcnow()
        trade.profit = mt5_service.get_closed_trade_profit(trade.mt5_ticket)
        await trade.save()
        await ws_manager.broadcast("positions_updated", {"closed_ticket": trade.mt5_ticket})
        return {"success": True, "profit": trade.profit}
    else:
        raise HTTPException(status_code=500, detail=close_result.get("error", "MT5 close failed"))


@router.post("/close-all")
async def close_all_trades(user: User = Depends(require_subscription)):
    from mt5_service import mt5_service
    from websocket_manager import ws_manager

    query = Trade.find(Trade.status == "open", Trade.mt5_ticket != None)
    if not user.is_admin:
        channels = await Channel.find(Channel.user_id == user.id).to_list()
        channel_ids = [c.id for c in channels]
        query = query.find({"channel_id": {"$in": channel_ids}})

    open_trades = await query.to_list()
    closed, failed = 0, 0
    for trade in open_trades:
        r = mt5_service.close_trade(trade.mt5_ticket, trade.symbol, trade.action, trade.lot_size)
        if r["success"]:
            trade.status = "closed"
            trade.closed_at = datetime.utcnow()
            trade.profit = mt5_service.get_closed_trade_profit(trade.mt5_ticket)
            await trade.save()
            closed += 1
        else:
            failed += 1

    await ws_manager.broadcast("positions_updated", {"closed_count": closed})
    return {"closed": closed, "failed": failed}


@router.get("/stats")
async def trade_stats(user: User = Depends(require_subscription)):
    if user.is_admin:
        all_trades = await Trade.find_all().to_list()
    else:
        channels = await Channel.find(Channel.user_id == user.id).to_list()
        channel_ids = [c.id for c in channels]
        all_trades = await Trade.find({"channel_id": {"$in": channel_ids}}).to_list()

    total = len(all_trades)
    open_t = [t for t in all_trades if t.status == "open"]
    closed_t = [t for t in all_trades if t.status == "closed"]
    closed_profit = [t for t in closed_t if t.profit is not None]
    wins = [t for t in closed_profit if t.profit > 0]
    losses = [t for t in closed_profit if t.profit < 0]

    total_profit = round(sum(t.profit for t in closed_profit), 2)
    floating = round(sum(t.profit for t in open_t if t.profit is not None), 2)
    win_rate = round(len(wins) / max(len(wins) + len(losses), 1) * 100, 1)

    return {
        "total_trades": total,
        "open_trades": len(open_t),
        "closed_trades": len(closed_t),
        "total_profit": total_profit,
        "floating_profit": floating,
        "wins": len(wins),
        "losses": len(losses),
        "win_rate": win_rate,
    }
