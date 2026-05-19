"""
Orchestrates signal → trade execution with risk management.
"""
import logging
from datetime import datetime
from models import Signal, Trade, Channel
from mt5_service import mt5_service
from config import settings

logger = logging.getLogger(__name__)


def _resolve_broker_symbol(parsed_symbol: str, channel: Channel) -> str:
    if channel and channel.symbol_overrides:
        for pair in channel.symbol_overrides.split(","):
            pair = pair.strip()
            if "=" in pair:
                src, dst = pair.split("=", 1)
                if src.strip().upper() == parsed_symbol.upper():
                    return dst.strip()

    for candidate in [parsed_symbol, parsed_symbol + "m", parsed_symbol + ".a",
                      parsed_symbol + "+", "GOLD" if parsed_symbol == "XAUUSD" else parsed_symbol]:
        info = mt5_service.get_symbol_info(candidate)
        if info:
            return candidate

    return parsed_symbol


async def execute_signal(signal_id: str) -> dict:
    signal = await Signal.get(signal_id)
    if not signal:
        return {"success": False, "error": "Signal not found"}

    channel = None
    if signal.channel_id:
        channel = await Channel.get(signal.channel_id)

    lot_size = channel.lot_size if channel else settings.DEFAULT_LOT_SIZE

    if signal.action == "CLOSE":
        return await _handle_close(signal, channel)

    if not signal.parsed_ok or signal.action not in ("BUY", "SELL"):
        signal.status = "skipped"
        signal.error_msg = "Not a valid BUY/SELL signal"
        await signal.save()
        return {"success": False, "error": "Not actionable signal"}

    broker_symbol = _resolve_broker_symbol(signal.symbol, channel)
    logger.info(f"Signal #{signal_id}: parsed symbol={signal.symbol} → broker symbol={broker_symbol}")

    tp_levels = [signal.tp1, signal.tp2, signal.tp3, signal.tp4, signal.tp5]
    tp_levels = [t for t in tp_levels if t]

    if not tp_levels:
        tp_levels = [None]

    if channel and channel.use_tp1_only:
        tp_levels = tp_levels[:1]

    lot_per_tp = round(lot_size / len(tp_levels), 2) if len(tp_levels) > 1 else lot_size
    lot_per_tp = max(lot_per_tp, 0.01)

    trades_created = []
    for i, tp in enumerate(tp_levels, 1):
        order_result = mt5_service.place_order(
            symbol=broker_symbol,
            order_type=signal.action,
            lot_size=lot_per_tp,
            entry_price=signal.entry_price,
            sl=signal.sl,
            tp=tp,
            comment=f"TG{str(signal.id)[-8:]}-TP{i}",
        )

        trade = Trade(
            signal_id=signal.id,
            channel_id=channel.id if channel else None,
            user_id=signal.user_id,
            symbol=broker_symbol,
            action=signal.action,
            lot_size=lot_per_tp,
            entry_price=signal.entry_price or 0.0,
            sl=signal.sl,
            tp=tp,
            tp_level=i,
            mt5_ticket=order_result.get("ticket"),
            status="open" if order_result["success"] else "error",
            error_msg=order_result.get("error"),
        )
        await trade.insert()
        trades_created.append(order_result)

    signal.status = "executed" if any(t["success"] for t in trades_created) else "failed"
    await signal.save()
    logger.info(f"Signal #{signal_id}: executed {len(trades_created)} trades on {broker_symbol}")
    return {"success": True, "trades": len(trades_created), "broker_symbol": broker_symbol}


async def _handle_close(signal: Signal, channel: Channel) -> dict:
    if not signal.symbol:
        return {"success": False, "error": "No symbol for close"}

    broker_symbol = _resolve_broker_symbol(signal.symbol, channel)

    open_trades = await Trade.find(
        Trade.symbol == broker_symbol,
        Trade.status == "open",
    ).to_list()

    closed = 0
    for trade in open_trades:
        if trade.mt5_ticket:
            close_result = mt5_service.close_trade(
                ticket=trade.mt5_ticket,
                symbol=trade.symbol,
                action=trade.action,
                lot_size=trade.lot_size,
            )
            if close_result["success"]:
                trade.status = "closed"
                trade.closed_at = datetime.utcnow()
                await trade.save()
                closed += 1

    signal.status = "executed"
    await signal.save()
    return {"success": True, "closed_trades": closed}
