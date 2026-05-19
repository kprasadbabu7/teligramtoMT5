import asyncio
import logging
from datetime import datetime
import colorlog
from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from database import init_db
from config import settings
from mt5_service import mt5_service
from telegram_service import telegram_service
from trade_manager import execute_signal
from models import Signal, Channel, Trade, User
from websocket_manager import ws_manager
from auth import hash_password

handler = colorlog.StreamHandler()
handler.setFormatter(colorlog.ColoredFormatter(
    "%(log_color)s%(levelname)-8s%(reset)s %(blue)s%(name)s%(reset)s - %(message)s"
))
logging.basicConfig(level=logging.INFO, handlers=[handler])
logger = logging.getLogger("main")

_profit_cache: dict[int, float] = {}


# ── Channel lookup ─────────────────────────────────────────────────────────────
async def _find_channel(telegram_id: str, username: str):
    ch = await Channel.find_one(Channel.telegram_id == telegram_id)
    if ch:
        return ch
    if username:
        uname = username.lstrip("@")
        all_channels = await Channel.find_all().to_list()
        for c in all_channels:
            if (c.username or "").lower() == uname.lower() or (c.telegram_id or "").lower() == uname.lower():
                c.telegram_id = telegram_id
                await c.save()
                logger.info(f"Channel '{c.name}' numeric ID updated to {telegram_id}")
                return c
    return None


# ── Telegram handler ───────────────────────────────────────────────────────────
async def on_telegram_message(raw_text: str, parsed, channel_info: dict):
    channel = await _find_channel(channel_info["telegram_id"], channel_info.get("username", ""))

    if channel and any([channel.kw_entry, channel.kw_tp1, channel.kw_tp2,
                        channel.kw_tp3, channel.kw_tp4, channel.kw_tp5, channel.kw_sl]):
        from signal_parser import parse_signal as _parse
        parsed = _parse(raw_text, {
            "entry": channel.kw_entry, "tp1": channel.kw_tp1, "tp2": channel.kw_tp2,
            "tp3": channel.kw_tp3,     "tp4": channel.kw_tp4, "tp5": channel.kw_tp5,
            "sl":   channel.kw_sl,
        })

    signal = Signal(
        channel_id=channel.id if channel else None,
        user_id=channel.user_id if channel else None,
        raw_text=raw_text,
        symbol=parsed.symbol, action=parsed.action,
        entry_price=parsed.entry_price, sl=parsed.sl,
        tp1=parsed.tp1, tp2=parsed.tp2, tp3=parsed.tp3,
        tp4=parsed.tp4, tp5=parsed.tp5,
        parsed_ok=parsed.parsed_ok, status="pending",
    )
    await signal.insert()

    await ws_manager.broadcast("new_signal", {
        "id": str(signal.id), "symbol": signal.symbol, "action": signal.action,
        "channel": channel_info["name"], "raw_text": raw_text[:200],
        "parsed_ok": parsed.parsed_ok,
    })
    logger.info(f"TG signal: {parsed.action} {parsed.symbol} @ {parsed.entry_price} | channel={'found' if channel else 'unregistered'}")

    if parsed.parsed_ok and (channel is None or channel.is_active):
        result_exec = await execute_signal(str(signal.id))
        await ws_manager.broadcast("signal_executed", {"id": str(signal.id), **result_exec})


# ── MT5 position sync ──────────────────────────────────────────────────────────
async def _apply_trailing_sl(closed_trade: Trade, all_open_trades: list, live_tickets: set):
    try:
        signal = await Signal.get(closed_trade.signal_id)
        if not signal:
            return

        channel = await Channel.get(signal.channel_id) if signal.channel_id else None
        if not channel or not channel.trailing_sl:
            return

        tp_values = [signal.tp1, signal.tp2, signal.tp3, signal.tp4, signal.tp5]
        level = closed_trade.tp_level
        if level == 1:
            new_sl = signal.entry_price
        elif 2 <= level <= 5:
            new_sl = tp_values[level - 2]
        else:
            return

        if not new_sl:
            return

        for t in all_open_trades:
            if (t.id != closed_trade.id
                    and t.signal_id == closed_trade.signal_id
                    and t.mt5_ticket in live_tickets):
                result = mt5_service.modify_trade_sl(t.mt5_ticket, t.symbol, new_sl, t.tp)
                if result["success"]:
                    t.sl = new_sl
                    await t.save()
                    logger.info(f"Trailing SL: #{t.mt5_ticket} (TP{t.tp_level}) SL → {new_sl} after TP{level} hit")
                else:
                    logger.warning(f"Trailing SL failed #{t.mt5_ticket}: {result.get('error')}")
    except Exception as e:
        logger.error(f"Trailing SL error: {e}", exc_info=True)


async def _sync_positions():
    if not mt5_service.connected:
        return
    try:
        open_trades = await Trade.find(Trade.status == "open").to_list()
        open_trades = [t for t in open_trades if t.mt5_ticket is not None]
        if not open_trades:
            return

        live = mt5_service.get_open_positions()
        live_tickets = {p["ticket"] for p in live}
        live_profit = {p["ticket"]: round(p["profit"], 2) for p in live}

        # Pending orders that filled: MT5 position ticket == order ticket in most cases,
        # but if not matched, try to find by comment (which contains the last 8 chars of signal id)
        db_tickets = {t.mt5_ticket for t in open_trades}
        unmatched_live = [p for p in live if p["ticket"] not in db_tickets]
        for pos in unmatched_live:
            comment = pos.get("comment", "")
            for t in open_trades:
                if t.mt5_ticket not in live_tickets and comment and str(t.mt5_ticket) in comment:
                    logger.info(f"Pending order filled: DB ticket {t.mt5_ticket} -> position {pos['ticket']}")
                    t.mt5_ticket = pos["ticket"]
                    await t.save()
                    live_tickets.add(pos["ticket"])
                    live_profit[pos["ticket"]] = round(pos["profit"], 2)

        _profit_cache.update(live_profit)

        updated = False
        closed_this_cycle = []
        for trade in open_trades:
            if trade.mt5_ticket in live_tickets:
                new_profit = live_profit[trade.mt5_ticket]
                if trade.profit != new_profit:
                    trade.profit = new_profit
                    await trade.save()
                    updated = True
            else:
                final_profit = _profit_cache.get(trade.mt5_ticket, trade.profit)
                trade.status = "closed"
                trade.closed_at = datetime.utcnow()
                trade.profit = final_profit
                await trade.save()
                updated = True
                logger.info(f"Trade #{trade.mt5_ticket} closed, profit={final_profit}")
                if final_profit and final_profit > 0 and trade.signal_id:
                    closed_this_cycle.append(trade)

        closed_this_cycle.sort(key=lambda t: t.tp_level)
        for closed_trade in closed_this_cycle:
            await _apply_trailing_sl(closed_trade, open_trades, live_tickets)

        if updated:
            await ws_manager.broadcast("positions_updated", {
                "open": len([t for t in open_trades if t.mt5_ticket in live_tickets]),
            })
    except Exception as e:
        logger.error(f"Position sync error: {e}", exc_info=True)


async def _sync_loop():
    await asyncio.sleep(5)
    while True:
        await _sync_positions()
        await asyncio.sleep(10)


# ── Seed admin user ────────────────────────────────────────────────────────────
async def _seed_admin():
    existing = await User.find_one(User.email == settings.ADMIN_EMAIL.lower())
    if not existing:
        admin = User(
            email=settings.ADMIN_EMAIL.lower(),
            hashed_password=hash_password(settings.ADMIN_PASSWORD),
            name="Admin",
            is_admin=True,
            is_active=True,
        )
        await admin.insert()
        logger.info(f"Admin user created: {settings.ADMIN_EMAIL}")
    else:
        logger.info("Admin user already exists")


# ── Telegram startup ───────────────────────────────────────────────────────────
async def _start_telegram():
    if not settings.TELEGRAM_API_ID or not settings.TELEGRAM_API_HASH or not settings.TELEGRAM_PHONE:
        logger.warning("Telegram not configured — set credentials in .env")
        return
    try:
        logger.info("Connecting to Telegram (enter OTP in terminal if prompted)...")
        telegram_service.set_message_callback(on_telegram_message)
        await telegram_service.start()
        channels = await Channel.find(Channel.is_active == True).to_list()
        ids = [c.telegram_id for c in channels]
        usernames = [c.username for c in channels if c.username]
        telegram_service.set_monitored_channels(ids + usernames)
        logger.info(f"Monitoring: {ids + usernames}")
        await ws_manager.broadcast("telegram_connected", {"connected": True})
    except Exception as e:
        logger.error(f"Telegram startup error: {e}")


# ── Lifespan ───────────────────────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting up...")
    await init_db()
    await _seed_admin()
    mt5_service.connect()
    asyncio.create_task(_start_telegram())
    asyncio.create_task(_sync_loop())
    yield
    logger.info("Shutting down...")
    await telegram_service.stop()
    mt5_service.disconnect()


# ── App ────────────────────────────────────────────────────────────────────────
app = FastAPI(title="Telegram → MT5 Signal Copier", version="2.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], allow_credentials=True,
    allow_methods=["*"], allow_headers=["*"],
)

from routers import signals, trades, channels, mt5, telegram  # noqa
from routers import auth as auth_router, admin as admin_router  # noqa
app.include_router(auth_router.router, prefix="/api")
app.include_router(admin_router.router, prefix="/api")
app.include_router(signals.router, prefix="/api")
app.include_router(trades.router, prefix="/api")
app.include_router(channels.router, prefix="/api")
app.include_router(mt5.router, prefix="/api")
app.include_router(telegram.router, prefix="/api")


@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await ws_manager.connect(ws)
    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect(ws)


@app.get("/")
async def root():
    return {
        "app": "TG-MT5 Copier", "version": "2.0.0",
        "mt5_connected": mt5_service.connected,
        "telegram_connected": telegram_service.running,
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host=settings.HOST, port=settings.PORT, reload=False)
