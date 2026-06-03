import asyncio
import json
import logging
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

import colorlog
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from mt5_service import mt5_service
from telegram_service import telegram_service
from signal_parser import parse_signal, is_update_message

# ── Logging ────────────────────────────────────────────────────────────────────
handler = colorlog.StreamHandler()
handler.setFormatter(colorlog.ColoredFormatter(
    "%(log_color)s%(levelname)-8s%(reset)s %(blue)s%(name)s%(reset)s - %(message)s"
))
logging.basicConfig(level=logging.INFO, handlers=[handler])
logger = logging.getLogger("main")

# ── Data directory ─────────────────────────────────────────────────────────────
# When frozen by PyInstaller the .py lives inside _internal/; user data must
# sit next to the .exe so it persists across updates.
import sys as _sys
if getattr(_sys, "frozen", False):
    DATA_DIR = Path(_sys.executable).parent / "data"
else:
    DATA_DIR = Path(__file__).parent / "data"
DATA_DIR.mkdir(exist_ok=True)

CHANNELS_FILE  = DATA_DIR / "channels.json"
SETTINGS_FILE  = DATA_DIR / "settings.json"
SIGNALS_FILE   = DATA_DIR / "signals.json"
REGISTRY_FILE  = DATA_DIR / "registry.json"
RUNNERS_FILE   = DATA_DIR / "runners.json"

# ── JSON helpers ───────────────────────────────────────────────────────────────
def _read(path: Path, default):
    try:
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        pass
    return default

def _write(path: Path, data):
    path.write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")

def load_channels() -> list:
    return _read(CHANNELS_FILE, [])

def save_channels(channels: list):
    _write(CHANNELS_FILE, channels)

def load_settings() -> dict:
    defaults = {
        "mt5": {"login": 0, "password": "", "server": ""},
        "telegram": {"api_id": 0, "api_hash": "", "phone": ""},
        "app": {"default_lot_size": 0.01, "magic_number": 20240101, "max_lot_size": 10.0},
    }
    s = _read(SETTINGS_FILE, {})
    for k, v in defaults.items():
        if k not in s:
            s[k] = v
        elif isinstance(v, dict):
            for kk, vv in v.items():
                s[k].setdefault(kk, vv)
    return s

def save_settings(s: dict):
    _write(SETTINGS_FILE, s)

def load_signals() -> list:
    return _read(SIGNALS_FILE, [])

def _save_signals(sigs: list):
    _write(SIGNALS_FILE, sigs)

def purge_signals() -> list:
    cutoff = (datetime.utcnow() - timedelta(hours=24)).isoformat()
    sigs = [s for s in load_signals() if s.get("received_at", "") >= cutoff]
    _save_signals(sigs)
    return sigs

def append_signal(sig: dict) -> dict:
    sigs = purge_signals()
    sigs.append(sig)
    _save_signals(sigs)
    return sig

def update_signal_status(signal_id: str, status: str, error_msg: str = ""):
    sigs = load_signals()
    for s in sigs:
        if s["id"] == signal_id:
            s["status"] = status
            if error_msg:
                s["error_msg"] = error_msg
            break
    _save_signals(sigs)

# ── WebSocket manager ──────────────────────────────────────────────────────────
class _WSManager:
    def __init__(self):
        self._conns: list[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self._conns.append(websocket)

    def disconnect(self, websocket: WebSocket):
        if websocket in self._conns:
            self._conns.remove(websocket)

    async def broadcast(self, event: str, data: dict):
        msg = json.dumps({"event": event, "data": data})
        dead = []
        for ws in self._conns:
            try:
                await ws.send_text(msg)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(ws)

ws_mgr = _WSManager()

# ── Signal registry ────────────────────────────────────────────────────────────
# Maps every position comment → originating signal metadata.
# Key: comment string e.g. "TGabcdef12-TP1"
# Value: {signal_id, channel_id, tp_level, telegram_message_id, symbol}
# Persisted to registry.json so trailing SL survives backend restarts.
_signal_registry: dict[str, dict] = {}


def _load_registry():
    _signal_registry.update(_read(REGISTRY_FILE, {}))


def _save_registry():
    _write(REGISTRY_FILE, _signal_registry)


def _register_trade(
    comment: str,
    signal_id: str,
    channel_id: Optional[str],
    tp_level: int,
    telegram_message_id: Optional[int],
    symbol: str,
    action: str = "BUY",
    entry_price: Optional[float] = None,
    sl: Optional[float] = None,
    tp1: Optional[float] = None,
    tp2: Optional[float] = None,
    tp3: Optional[float] = None,
    tp4: Optional[float] = None,
    tp5: Optional[float] = None,
):
    _signal_registry[comment] = {
        "signal_id":           signal_id,
        "channel_id":          channel_id,
        "tp_level":            tp_level,
        "telegram_message_id": telegram_message_id,
        "symbol":              symbol,
        "action":              action,
        "ts":                  datetime.utcnow().isoformat(),
        "entry_price":         entry_price,
        "sl":                  sl,
        "tp1":                 tp1,
        "tp2":                 tp2,
        "tp3":                 tp3,
        "tp4":                 tp4,
        "tp5":                 tp5,
    }
    _save_registry()


# ── Runner positions (last surviving trade from a signal group) ────────────────
# Key: MT5 ticket (int).  Value: {signal_id, action, distance, symbol, channel_id}
# Persisted to runners.json so trailing continues after backend restart.
_runner_positions: dict[int, dict] = {}


def _load_runners():
    raw = _read(RUNNERS_FILE, {})
    for k, v in raw.items():
        try:
            _runner_positions[int(k)] = v
        except (ValueError, TypeError):
            pass


def _save_runners():
    _write(RUNNERS_FILE, {str(k): v for k, v in _runner_positions.items()})


# ── Trailing SL ────────────────────────────────────────────────────────────────
_prev_tickets: set[int] = set()
_ticket_comments: dict[int, str] = {}

async def _apply_trailing_sl(closed_ticket: int, open_positions: list[dict]):
    """
    Staged position management triggered when a TP-level trade closes.

    Rules:
      TP1 hit  → move all remaining SLs to entry (breakeven)
      TP2 hit  → move all remaining SLs to TP1
      TP(N) hit → move all remaining SLs to TP(N-1)

    When only 1 sibling remains after the SL move, it becomes a runner:
      Trailing distance = |TP(hit) - TP(hit-1)|   (absolute, same for BUY and SELL)
      BUY  runner: SL trails at (current_price - distance), only moves up
      SELL runner: SL trails at (current_price + distance), only moves down
    """
    comment = _ticket_comments.get(closed_ticket, "")
    if not comment or "-TP" not in comment:
        logger.warning(f"Trailing SL: no -TP comment on #{closed_ticket} — skipping")
        return

    # ── Resolve signal identity ────────────────────────────────────────────────
    reg = _signal_registry.get(comment)
    if reg:
        signal_id   = reg["signal_id"]
        channel_id  = reg["channel_id"]
        tp_level    = reg["tp_level"]
        tg_msg_id   = reg.get("telegram_message_id")
        entry_price = reg.get("entry_price")
        action      = reg.get("action", "BUY")
        tp_values   = [reg.get(f"tp{i}") for i in range(1, 6)]
    else:
        parts = comment.split("-TP")
        if len(parts) != 2:
            return
        try:
            tp_level = int(parts[1])
        except ValueError:
            return
        signal_prefix = parts[0]
        sig = next(
            (s for s in load_signals() if f"TG{str(s.get('id',''))[-8:]}" == signal_prefix),
            None,
        )
        if not sig:
            logger.warning(f"Trailing SL: prefix '{signal_prefix}' not found — skipping")
            return
        signal_id   = sig["id"]
        channel_id  = sig.get("channel_id")
        tg_msg_id   = sig.get("telegram_message_id")
        entry_price = sig.get("entry_price")
        action      = sig.get("action", "BUY")
        tp_values   = [sig.get(f"tp{i}") for i in range(1, 6)]
        reg         = None

    # ── Channel gate ──────────────────────────────────────────────────────────
    channel = next((c for c in load_channels() if c["id"] == channel_id), None) if channel_id else None
    if channel_id and not channel:
        logger.warning(f"Trailing SL: channel {channel_id} not found — skipping")
        return
    if channel and not channel.get("trailing_sl", False):
        logger.info(f"Trailing SL: channel '{channel.get('name')}' trailing_sl=False — skipping")
        return

    channel_name = channel.get("name", "?") if channel else "?"

    # ── Determine new SL price ─────────────────────────────────────────────────
    # TP1 hit → SL to entry (breakeven)
    # TP(N) hit → SL to TP(N-1)
    if tp_level == 1:
        new_sl = entry_price
    elif 2 <= tp_level <= 5:
        new_sl = tp_values[tp_level - 2]   # TP(N-1)
    else:
        logger.warning(f"Trailing SL: TP level {tp_level} out of range — skipping")
        return

    if not new_sl:
        logger.warning(
            f"Trailing SL: cannot determine new SL for TP{tp_level} hit "
            f"(entry={entry_price}, tps={[t for t in tp_values if t]})"
        )
        return

    # ── Find sibling positions ─────────────────────────────────────────────────
    if reg:
        siblings = [
            p for p in open_positions
            if _signal_registry.get(p.get("comment", ""), {}).get("signal_id") == signal_id
        ]
    else:
        signal_prefix = comment.split("-TP")[0]
        siblings = [
            p for p in open_positions
            if p.get("comment", "").startswith(signal_prefix)
        ]

    logger.info(
        f"Trailing SL: TP{tp_level} hit | new_sl={new_sl} | "
        f"channel='{channel_name}' | signal={signal_id[-8:]} | "
        f"{len(siblings)} sibling(s) remaining"
    )

    # ── Move SL on all siblings ────────────────────────────────────────────────
    updated = 0
    for pos in siblings:
        current_sl = pos.get("sl") or 0
        # Only update if the new SL is more favourable (never widen it)
        if action == "BUY" and current_sl and new_sl <= current_sl:
            logger.info(f"  #{pos['ticket']} BUY SL already better ({current_sl} >= {new_sl}) — skip")
            continue
        if action == "SELL" and current_sl and new_sl >= current_sl:
            logger.info(f"  #{pos['ticket']} SELL SL already better ({current_sl} <= {new_sl}) — skip")
            continue

        r = mt5_service.modify_trade_sl(pos["ticket"], pos["symbol"], new_sl, pos.get("tp"))
        if r["success"]:
            updated += 1
            logger.info(f"  #{pos['ticket']} [{pos.get('comment','')}] SL {current_sl} -> {new_sl} OK")
        else:
            logger.warning(f"  #{pos['ticket']} SL update FAILED: {r.get('error')}")

    # ── Promote to runner if only 1 sibling left (new version only) ──────────────
    trailing_version = channel.get("trailing_sl_version", "new") if channel else "new"
    if trailing_version == "new" and len(siblings) == 1:
        runner_pos    = siblings[0]
        runner_ticket = runner_pos["ticket"]

        # Trailing distance = |TP(hit) - TP(hit-1)|
        curr_tp = tp_values[tp_level - 1] if tp_level >= 1 else None   # TP just hit
        prev_tp = tp_values[tp_level - 2] if tp_level >= 2 else entry_price  # one before

        if curr_tp and prev_tp:
            distance = abs(curr_tp - prev_tp)
        else:
            distance = 10.0   # sensible fallback

        _runner_positions[runner_ticket] = {
            "signal_id":  signal_id,
            "channel_id": channel_id,
            "action":     action,
            "distance":   distance,
            "symbol":     runner_pos["symbol"],
        }
        _save_runners()
        logger.info(
            f"Runner activated: #{runner_ticket} [{runner_pos.get('comment','')}] "
            f"action={action} distance={distance} [version=new]"
        )
        await ws_mgr.broadcast("runner_activated", {
            "ticket":   runner_ticket,
            "symbol":   runner_pos["symbol"],
            "action":   action,
            "distance": distance,
        })
    elif trailing_version == "old":
        logger.info(f"Trailing SL [old version]: SL moved on {updated} sibling(s), no runner promotion")

    if updated > 0:
        await ws_mgr.broadcast("trailing_sl_applied", {
            "ticket":        closed_ticket,
            "new_sl":        new_sl,
            "tp_level":      tp_level,
            "channel_id":    channel_id,
            "channel_name":  channel_name,
            "signal_id":     signal_id,
            "updated_count": updated,
        })
    else:
        logger.warning(f"Trailing SL: 0 siblings updated for signal {signal_id[-8:]}")


async def _trail_runners(current: dict):
    """
    Called every sync cycle.  For each active runner position, trail the SL
    based on current market price and the pre-calculated distance.

    BUY  runner: new_sl = current_price - distance  (only moves up)
    SELL runner: new_sl = current_price + distance  (only moves down)
    """
    if not _runner_positions:
        return

    # Remove stale runners (position closed since last cycle)
    stale = [t for t in list(_runner_positions) if t not in current]
    for t in stale:
        logger.info(f"Runner #{t} closed — removing from runner list")
        del _runner_positions[t]
    if stale:
        _save_runners()

    for ticket, runner in list(_runner_positions.items()):
        pos = current.get(ticket)
        if not pos:
            continue

        current_price = pos.get("current_price") or 0
        current_sl    = pos.get("sl") or 0
        distance      = runner["distance"]
        action        = runner["action"]
        symbol        = runner["symbol"]

        sym_info = mt5_service.get_symbol_info(symbol)
        digits   = sym_info.get("digits", 5) if sym_info else 5

        if action == "BUY":
            new_sl = round(current_price - distance, digits)
            if current_sl and new_sl <= current_sl:
                continue   # SL already at or above this level — no improvement
        else:  # SELL
            new_sl = round(current_price + distance, digits)
            if current_sl and new_sl >= current_sl:
                continue   # SL already at or below this level — no improvement

        r = mt5_service.modify_trade_sl(ticket, symbol, new_sl, pos.get("tp"))
        if r["success"]:
            logger.info(
                f"Runner #{ticket} {action} trailing: "
                f"price={current_price} SL {current_sl} -> {new_sl} (dist={distance})"
            )
            await ws_mgr.broadcast("runner_trailing", {
                "ticket":   ticket,
                "symbol":   symbol,
                "action":   action,
                "new_sl":   new_sl,
                "price":    current_price,
                "distance": distance,
            })
        else:
            logger.warning(f"Runner #{ticket} SL update failed: {r.get('error')}")

# ── Position sync loop ─────────────────────────────────────────────────────────
async def _sync_positions():
    global _prev_tickets
    if not mt5_service.connected:
        return
    try:
        positions = mt5_service.get_open_positions()
        current = {p["ticket"]: p for p in positions}
        current_set = set(current.keys())
        current_list = list(current.values())

        # Always refresh comment cache for all open positions
        for ticket, pos in current.items():
            _ticket_comments[ticket] = pos.get("comment", "")

        closed = _prev_tickets - current_set
        if closed:
            for ticket in closed:
                comment = _ticket_comments.get(ticket, "")
                logger.info(f"Position #{ticket} closed (comment='{comment}')")

                if not comment or "-TP" not in comment:
                    logger.info(f"  Non-TG position — skipping trailing SL")
                    continue

                # ── Sibling detection (registry-first, comment-prefix fallback) ──
                # A TP hit closes ONE position; an SL/stop-out closes ALL with same SL.
                # If sibling positions from the SAME signal are still open → TP hit.
                reg = _signal_registry.get(comment, {})
                if reg:
                    sig_id = reg["signal_id"]
                    siblings = [
                        p for p in current_list
                        if _signal_registry.get(p.get("comment", ""), {}).get("signal_id") == sig_id
                    ]
                    src = "registry"
                else:
                    signal_prefix = comment.split("-TP")[0]
                    siblings = [
                        p for p in current_list
                        if p.get("comment", "").startswith(signal_prefix)
                    ]
                    src = "prefix-fallback"

                if siblings:
                    logger.info(
                        f"  TP hit [{src}] — {len(siblings)} sibling(s) still open → trailing SL"
                    )
                    await _apply_trailing_sl(ticket, current_list)
                else:
                    logger.info(
                        f"  No siblings [{src}] — SL/manual/all-TPs closed, skipping trailing SL"
                    )

            await ws_mgr.broadcast("positions_updated", {"open": len(current_set)})

        # Trail runner positions every cycle (not just when something closes)
        await _trail_runners(current)

        _prev_tickets = current_set
    except Exception as e:
        logger.error(f"Sync error: {e}", exc_info=True)

async def _cancel_stale_pending_orders():
    """
    Cancel TG-copier pending orders that haven't filled within 30 minutes.
    Uses the signal registry timestamp (UTC) so broker timezone offsets don't matter.
    Only touches orders whose comment starts with 'TG' (placed by this system).
    """
    if not mt5_service.connected:
        return
    try:
        orders = mt5_service.get_pending_orders()
        if not orders:
            return
        now = datetime.utcnow()
        for order in orders:
            comment = order.get("comment", "")
            if not comment.startswith("TG"):
                continue
            reg = _signal_registry.get(comment, {})
            if not reg:
                continue
            try:
                placed_at = datetime.fromisoformat(reg["ts"])
            except (KeyError, ValueError):
                continue
            age_min = (now - placed_at).total_seconds() / 60
            if age_min < 30:
                continue
            result = mt5_service.cancel_pending_order(order["ticket"])
            if result["success"]:
                logger.info(
                    f"Auto-cancelled stale pending #{order['ticket']} "
                    f"[{comment}] — unfilled for {age_min:.0f} min"
                )
                await ws_mgr.broadcast("pending_cancelled", {
                    "ticket":      order["ticket"],
                    "symbol":      order["symbol"],
                    "comment":     comment,
                    "age_minutes": round(age_min, 1),
                })
            else:
                logger.warning(
                    f"Failed to cancel stale pending #{order['ticket']}: {result.get('error')}"
                )
    except Exception as e:
        logger.error(f"Stale pending check error: {e}", exc_info=True)


async def _sync_loop():
    _stale_tick = 0
    while True:
        await asyncio.sleep(3)
        await _sync_positions()
        await _check_telegram_alive()
        _stale_tick += 1
        if _stale_tick >= 20:     # every 60 s (20 × 3 s)
            _stale_tick = 0
            await _cancel_stale_pending_orders()

async def _check_telegram_alive():
    """Reconnect Telegram if it silently dropped."""
    if telegram_service.running:
        try:
            if telegram_service.client and not telegram_service.client.is_connected():
                logger.warning("Telegram disconnected — reconnecting...")
                await _start_telegram()
        except Exception:
            pass

# ── Symbol resolution ──────────────────────────────────────────────────────────
def _resolve_symbol(symbol: str, channel: Optional[dict]) -> str:
    # Channel-specific override first
    if channel and channel.get("symbol_overrides"):
        for pair in channel["symbol_overrides"].split(","):
            pair = pair.strip()
            if "=" in pair:
                src, dst = pair.split("=", 1)
                if src.strip().upper() == symbol.upper():
                    return dst.strip()

    # Try common broker-suffix variants until MT5 accepts one
    for candidate in [symbol, symbol + "m", symbol + ".a", symbol + "+"]:
        try:
            if mt5_service.get_symbol_info(candidate):
                return candidate
        except Exception:
            continue

    # Last-resort: collect all active channel overrides and apply any matching one
    for ch in load_channels():
        if ch.get("is_active") and ch.get("symbol_overrides"):
            for pair in ch["symbol_overrides"].split(","):
                pair = pair.strip()
                if "=" in pair:
                    src, dst = pair.split("=", 1)
                    if src.strip().upper() == symbol.upper():
                        logger.info(f"Symbol override from channel '{ch['name']}': {symbol} → {dst.strip()}")
                        return dst.strip()

    return symbol

# ── Trade execution ────────────────────────────────────────────────────────────
async def execute_signal(signal: dict) -> dict:
    s = load_settings()
    default_lot = s.get("app", {}).get("default_lot_size", 0.01)

    channel = next((c for c in load_channels() if c["id"] == signal.get("channel_id")), None)
    lot_size = channel.get("lot_size", default_lot) if channel else default_lot

    if signal.get("action") == "CLOSE":
        return _handle_close(signal, channel)

    if not signal.get("parsed_ok") or signal.get("action") not in ("BUY", "SELL"):
        return {"success": False, "error": "Not a valid BUY/SELL signal"}

    if not signal.get("sl"):
        # Try to compute SL from pips: signal text says "100 pips" or channel has default
        sl_pips = signal.get("sl_pips") or (channel.get("default_sl_pips", 0) if channel else 0)
        if sl_pips and sl_pips > 0 and signal.get("entry_price"):
            sym_info = mt5_service.get_symbol_info(
                _resolve_symbol(signal.get("symbol", ""), channel)
            )
            point = sym_info.get("point", 0.01) if sym_info else 0.01
            digits = sym_info.get("digits", 2) if sym_info else 2
            pip_size = point * 10   # 1 pip = 10 points (universal MT5 convention)
            distance = sl_pips * pip_size
            entry = signal["entry_price"]
            if signal["action"] == "SELL":
                signal["sl"] = round(entry + distance, digits)
            else:
                signal["sl"] = round(entry - distance, digits)
            logger.info(
                f"SL computed from {sl_pips} pips: entry={entry} → SL={signal['sl']} "
                f"(pip_size={pip_size} digits={digits})"
            )
        else:
            return {"success": False, "needs_sl": True}

    tp_values = [signal.get(f"tp{i}") for i in range(1, 6)]
    tp_values = [t for t in tp_values if t]
    if not tp_values:
        logger.warning(f"Signal {signal['id'][:8]} has no TP — skipping execution")
        return {"success": False, "error": "No TP in signal — trade not placed"}

    if channel:
        if channel.get("use_tp1_only"):
            tp_values = tp_values[:1]
        elif channel.get("max_tps", 0) > 0:
            tp_values = tp_values[:channel["max_tps"]]

    lot_per_tp = round(lot_size / len(tp_values), 2) if len(tp_values) > 1 else lot_size
    lot_per_tp = max(lot_per_tp, 0.01)

    broker_symbol = _resolve_symbol(signal.get("symbol", ""), channel)
    signal_id = signal["id"]
    placed = 0

    is_new_trailing = (
        channel and channel.get("trailing_sl") and
        channel.get("trailing_sl_version", "new") == "new"
    )
    last_tp_index = len(tp_values)

    last_error = ""
    for i, tp in enumerate(tp_values, 1):
        trade_comment = f"TG{signal_id[-8:]}-TP{i}"
        # Last position in new trailing SL mode has no TP — it becomes a runner
        order_tp = None if (is_new_trailing and i == last_tp_index) else tp
        try:
            result = mt5_service.place_order(
                symbol=broker_symbol,
                order_type=signal["action"],
                lot_size=lot_per_tp,
                entry_price=signal.get("entry_price"),
                sl=signal.get("sl"),
                tp=order_tp,
                comment=trade_comment,
            )
        except Exception as exc:
            last_error = str(exc)
            logger.error(f"Trade exception TP{i}: {exc}", exc_info=True)
            continue

        if result["success"]:
            placed += 1
            _register_trade(
                comment=trade_comment,
                signal_id=signal_id,
                channel_id=signal.get("channel_id"),
                tp_level=i,
                telegram_message_id=signal.get("telegram_message_id"),
                symbol=broker_symbol,
                action=signal.get("action", "BUY"),
                entry_price=signal.get("entry_price"),
                sl=signal.get("sl"),
                tp1=signal.get("tp1"),
                tp2=signal.get("tp2"),
                tp3=signal.get("tp3"),
                tp4=signal.get("tp4"),
                tp5=signal.get("tp5"),
            )
            logger.info(
                f"Trade placed: {signal['action']} {broker_symbol} TP{i} "
                f"#{result['ticket']} comment='{trade_comment}'"
            )
        else:
            last_error = result.get("error", "unknown error")
            logger.error(f"Trade failed TP{i}: {last_error}")

    return {
        "success": placed > 0,
        "trades": placed,
        "broker_symbol": broker_symbol,
        "error": last_error if placed == 0 else "",
    }

def _handle_close(signal: dict, channel: Optional[dict]) -> dict:
    broker_symbol = _resolve_symbol(signal.get("symbol", ""), channel)
    positions = mt5_service.get_open_positions()
    closed = 0
    for pos in positions:
        if pos["symbol"] == broker_symbol:
            r = mt5_service.close_trade(pos["ticket"], pos["symbol"], pos["type"], pos["volume"])
            if r["success"]:
                closed += 1
    return {"success": True, "closed": closed}

# ── Telegram channel lookup ────────────────────────────────────────────────────
def _norm_id(s: str) -> str:
    s = str(s).strip()
    if s.startswith("-100"):
        return s[4:]
    if s.startswith("-"):
        return s[1:]
    return s

def _strip_tg_url(s: str) -> str:
    """Strip https://t.me/, http://t.me/, t.me/ from a username."""
    for prefix in ("https://t.me/", "http://t.me/", "t.me/"):
        if s.startswith(prefix):
            return s[len(prefix):]
    return s

def _find_channel(telegram_id: str, username: str) -> Optional[dict]:
    channels = load_channels()
    uname = _strip_tg_url(username.lower().lstrip("@")) if username else ""
    for c in channels:
        c_tid = str(c.get("telegram_id", ""))
        c_uname = _strip_tg_url((c.get("username", "") or "").lower().lstrip("@"))
        # Normalize stored telegram_id in case user put a username there
        c_tid_as_uname = _strip_tg_url(c_tid.lower().lstrip("@"))

        if c_tid == telegram_id or _norm_id(c_tid) == _norm_id(telegram_id):
            return c

        # Match by username field OR by username stored in telegram_id field
        matched_uname = uname and (c_uname == uname or c_tid_as_uname == uname)
        if matched_uname:
            # Persist the real numeric ID for faster future lookups
            channels_list = load_channels()
            for ch in channels_list:
                if ch["id"] == c["id"]:
                    ch["telegram_id"] = telegram_id
            save_channels(channels_list)
            c["telegram_id"] = telegram_id
            return c
    return None

# ── Telegram message handler ───────────────────────────────────────────────────
async def on_message(raw_text: str, parsed, channel_info: dict):
    channel = _find_channel(
        channel_info.get("telegram_id", ""),
        channel_info.get("username", ""),
    )

    if channel and any([channel.get("kw_entry"), channel.get("kw_tp1"), channel.get("kw_sl")]):
        parsed = parse_signal(raw_text, {
            "entry": channel.get("kw_entry", ""),
            "tp1":   channel.get("kw_tp1", ""),
            "tp2":   channel.get("kw_tp2", ""),
            "tp3":   channel.get("kw_tp3", ""),
            "tp4":   channel.get("kw_tp4", ""),
            "tp5":   channel.get("kw_tp5", ""),
            "sl":    channel.get("kw_sl", ""),
        })

    signal = {
        "id":                   str(uuid.uuid4()),
        "channel_id":           channel["id"] if channel else None,
        "channel_name":         channel_info.get("name", ""),
        "telegram_message_id":  channel_info.get("message_id"),
        "raw_text":             raw_text,
        "symbol":               parsed.symbol,
        "action":               parsed.action,
        "entry_price":          parsed.entry_price,
        "sl":                   parsed.sl,
        "sl_pips":              parsed.sl_pips,
        "tp1":                  parsed.tp1,
        "tp2":                  parsed.tp2,
        "tp3":                  parsed.tp3,
        "tp4":                  parsed.tp4,
        "tp5":                  parsed.tp5,
        "parsed_ok":            parsed.parsed_ok,
        "status":               "pending",
        "received_at":          datetime.utcnow().isoformat(),
    }
    append_signal(signal)

    await ws_mgr.broadcast("new_signal", {
        "id":        signal["id"],
        "symbol":    signal["symbol"],
        "action":    signal["action"],
        "channel":   channel_info.get("name", ""),
        "raw_text":  raw_text[:200],
        "parsed_ok": parsed.parsed_ok,
    })

    logger.info(f"Signal: {parsed.action} {parsed.symbol} @ {parsed.entry_price} | channel={'found' if channel else 'unregistered'}")

    if parsed.parsed_ok and (channel is None or channel.get("is_active", True)):
        result = await execute_signal(signal)
        if result.get("needs_sl"):
            update_signal_status(signal["id"], "needs_sl")
            await ws_mgr.broadcast("signal_needs_sl", {
                "id":          signal["id"],
                "symbol":      signal["symbol"],
                "action":      signal["action"],
                "entry_price": signal["entry_price"],
                "raw_text":    raw_text[:120],
            })
        else:
            status = "executed" if result.get("success") else "failed"
            update_signal_status(signal["id"], status, result.get("error", ""))
            await ws_mgr.broadcast("signal_executed", {"id": signal["id"], **result})

# ── Telegram startup ───────────────────────────────────────────────────────────
async def _start_telegram():
    s = load_settings()
    tg = s.get("telegram", {})
    api_id   = tg.get("api_id", 0)
    api_hash = tg.get("api_hash", "")
    phone    = tg.get("phone", "")

    if not api_id or not api_hash or not phone:
        logger.warning("Telegram not configured — add credentials in Connections page")
        return
    try:
        telegram_service.set_message_callback(on_message)
        await telegram_service.start(api_id=api_id, api_hash=api_hash, phone=phone)
        _refresh_monitored()
        await ws_mgr.broadcast("telegram_connected", {"connected": True})
    except Exception as e:
        logger.error(f"Telegram startup error: {e}")

def _refresh_monitored():
    channels = load_channels()
    active = [c for c in channels if c.get("is_active", True)]
    ids       = [c["telegram_id"] for c in active if c.get("telegram_id")]
    usernames = [c["username"] for c in active if c.get("username")]
    telegram_service.set_monitored_channels(ids + usernames)
    logger.info(f"Monitoring {len(ids + usernames)} channels")

# ── Lifespan ───────────────────────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting TG→MT5 Copier (lite)...")

    # Load signal registry (comment → signal metadata) before anything else
    _load_registry()
    if _signal_registry:
        logger.info(f"Loaded signal registry: {len(_signal_registry)} trade entries")

    # Load persisted runner positions
    _load_runners()
    if _runner_positions:
        logger.info(f"Loaded {len(_runner_positions)} runner position(s) from disk")

    s = load_settings()
    mt5 = s.get("mt5", {})
    if mt5.get("login") and mt5.get("password") and mt5.get("server"):
        mt5_service.connect(login=mt5["login"], password=mt5["password"], server=mt5["server"])
    else:
        mt5_service.connect()

    # Preload comment cache from any positions already open in MT5
    # (survives backend restart — TP tracking continues for existing trades)
    if mt5_service.connected:
        live_tickets = set()
        for pos in mt5_service.get_open_positions():
            _ticket_comments[pos["ticket"]] = pos.get("comment", "")
            _prev_tickets.add(pos["ticket"])
            live_tickets.add(pos["ticket"])
        if _prev_tickets:
            logger.info(f"Preloaded {len(_prev_tickets)} open positions into comment cache")

        # Remove stale runner entries that are no longer open in MT5
        stale_runners = [t for t in list(_runner_positions) if t not in live_tickets]
        for t in stale_runners:
            logger.info(f"Removing stale runner #{t} (not in live MT5 positions)")
            del _runner_positions[t]
        if stale_runners:
            _save_runners()
        if _runner_positions:
            logger.info(f"Active runner(s) after validation: {list(_runner_positions.keys())}")

    asyncio.create_task(_start_telegram())
    asyncio.create_task(_sync_loop())
    yield
    await telegram_service.stop()
    mt5_service.disconnect()

# ── App ────────────────────────────────────────────────────────────────────────
app = FastAPI(title="TG→MT5 Copier Lite", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], allow_credentials=True,
    allow_methods=["*"], allow_headers=["*"],
)

# ═══════════════════════════════════════════════════════════════════════════════
# ROUTES
# ═══════════════════════════════════════════════════════════════════════════════

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await ws_mgr.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_mgr.disconnect(websocket)

@app.get("/api/health")
def health():
    return {"ok": True}

# ── MT5 ────────────────────────────────────────────────────────────────────────
@app.get("/api/mt5/account")
def get_mt5_account():
    if not mt5_service.connected:
        return {"connected": False}
    info = mt5_service.get_account_info()
    return {"connected": True, **info}

class MT5ConnectBody(BaseModel):
    login: int
    password: str
    server: str

@app.post("/api/mt5/connect")
def connect_mt5(body: MT5ConnectBody):
    mt5_service.disconnect()
    ok = mt5_service.connect(login=body.login, password=body.password, server=body.server)
    if ok:
        s = load_settings()
        s["mt5"] = {"login": body.login, "password": body.password, "server": body.server}
        save_settings(s)
    return {"success": ok, "connected": mt5_service.connected}

# ── Telegram ───────────────────────────────────────────────────────────────────
@app.get("/api/telegram/status")
def telegram_status():
    channels = load_channels()
    return {
        "connected": telegram_service.running,
        "monitored_channels": sum(1 for c in channels if c.get("is_active", True)),
    }

class TelegramConnectBody(BaseModel):
    api_id: int
    api_hash: str
    phone: str

@app.post("/api/telegram/connect")
async def connect_telegram(body: TelegramConnectBody):
    s = load_settings()
    s["telegram"] = {"api_id": body.api_id, "api_hash": body.api_hash, "phone": body.phone}
    save_settings(s)
    await telegram_service.stop()
    asyncio.create_task(_start_telegram())
    return {"success": True, "message": "Reconnecting..."}

# ── Settings ───────────────────────────────────────────────────────────────────
@app.get("/api/settings")
def get_settings():
    s = load_settings()
    safe = json.loads(json.dumps(s))
    if safe.get("mt5", {}).get("password"):
        safe["mt5"]["password_set"] = True
        safe["mt5"]["password"] = ""
    return safe

@app.put("/api/settings")
async def update_settings(body: dict):
    s = load_settings()
    for section in ("mt5", "telegram", "app"):
        if section in body:
            if section == "mt5" and not body["mt5"].get("password"):
                body["mt5"]["password"] = s.get("mt5", {}).get("password", "")
            s[section] = {**s.get(section, {}), **body[section]}
    save_settings(s)
    return {"success": True}

# ── Channels ───────────────────────────────────────────────────────────────────
@app.get("/api/channels")
def get_channels():
    return load_channels()

class ChannelBody(BaseModel):
    name: str
    telegram_id: str
    username: str = ""
    is_active: bool = True
    lot_size: float = 0.01
    trailing_sl: bool = False
    trailing_sl_version: str = "new"   # "new" or "old"
    use_tp1_only: bool = False
    max_tps: int = 5
    default_sl_pips: float = 0   # fallback SL pips when signal has no numeric SL
    allowed_symbols: str = ""
    symbol_overrides: str = ""
    kw_entry: str = ""
    kw_tp1: str = ""
    kw_tp2: str = ""
    kw_tp3: str = ""
    kw_tp4: str = ""
    kw_tp5: str = ""
    kw_sl: str = ""

@app.post("/api/channels")
async def add_channel(body: ChannelBody):
    channels = load_channels()
    ch = {"id": str(uuid.uuid4()), **body.model_dump()}
    channels.append(ch)
    save_channels(channels)
    _refresh_monitored()
    return ch

@app.put("/api/channels/{channel_id}")
async def edit_channel(channel_id: str, body: ChannelBody):
    channels = load_channels()
    idx = next((i for i, c in enumerate(channels) if c["id"] == channel_id), None)
    if idx is None:
        raise HTTPException(404, "Channel not found")
    channels[idx] = {"id": channel_id, **body.model_dump()}
    save_channels(channels)
    _refresh_monitored()
    return channels[idx]

@app.delete("/api/channels/{channel_id}")
async def delete_channel(channel_id: str):
    channels = [c for c in load_channels() if c["id"] != channel_id]
    save_channels(channels)
    _refresh_monitored()
    return {"success": True}

# ── Signals ────────────────────────────────────────────────────────────────────
@app.get("/api/signals")
def get_signals(limit: int = 100, channel_id: Optional[str] = None,
                start: Optional[str] = None, end: Optional[str] = None):
    sigs = list(reversed(purge_signals()))
    if channel_id:
        sigs = [s for s in sigs if s.get("channel_id") == channel_id]
    if start:
        sigs = [s for s in sigs if s.get("received_at", "") >= start]
    if end:
        sigs = [s for s in sigs if s.get("received_at", "") <= end]
    return sigs[:limit]

class ManualSignalBody(BaseModel):
    text: str
    execute: bool = True
    channel_id: Optional[str] = None

@app.post("/api/signals/manual")
async def manual_signal(body: ManualSignalBody):
    parsed = parse_signal(body.text)
    signal = {
        "id":           str(uuid.uuid4()),
        "channel_id":   body.channel_id,
        "channel_name": "Manual",
        "raw_text":     body.text,
        "symbol":       parsed.symbol,
        "action":       parsed.action,
        "entry_price":  parsed.entry_price,
        "sl":           parsed.sl,
        "sl_pips":      parsed.sl_pips,
        "tp1":          parsed.tp1,
        "tp2":          parsed.tp2,
        "tp3":          parsed.tp3,
        "tp4":          parsed.tp4,
        "tp5":          parsed.tp5,
        "parsed_ok":    parsed.parsed_ok,
        "status":       "pending",
        "received_at":  datetime.utcnow().isoformat(),
    }
    append_signal(signal)

    result = {"parsed": parsed.__dict__}
    if body.execute and parsed.parsed_ok:
        exec_result = await execute_signal(signal)
        status = "executed" if exec_result.get("success") else "failed"
        if exec_result.get("needs_sl"):
            status = "needs_sl"
        update_signal_status(signal["id"], status)
        result["execution"] = exec_result
        signal["status"] = status

    return {**result, "signal_id": signal["id"], "signal": signal}

@app.post("/api/signals/{signal_id}/set_sl")
async def set_signal_sl(signal_id: str, body: dict):
    sl = body.get("sl")
    sigs = load_signals()
    sig = next((s for s in sigs if s["id"] == signal_id), None)
    if not sig:
        raise HTTPException(404, "Signal not found")
    sig["sl"] = sl
    sig["status"] = "pending"
    _save_signals(sigs)
    result = await execute_signal(sig)
    status = "executed" if result.get("success") else "failed"
    update_signal_status(signal_id, status)
    return result

# ── Trades (all from MT5) ──────────────────────────────────────────────────────
@app.get("/api/trades/open")
def get_open_trades():
    return {"positions": mt5_service.get_open_positions()}

@app.get("/api/trades/pending")
def get_pending_trades():
    return {"orders": mt5_service.get_pending_orders()}

@app.get("/api/trades/history")
def get_trade_history(hours: int = 24):
    if not mt5_service.connected:
        return {"deals": []}
    try:
        import MetaTrader5 as mt5
        from_dt = datetime.now() - timedelta(hours=hours)
        deals = mt5.history_deals_get(from_dt, datetime.now())
        if not deals:
            return {"deals": []}
        result = []
        type_map = {0: "BUY", 1: "SELL"}
        for d in deals:
            if getattr(d, "entry", -1) == 0:
                continue
            result.append({
                "ticket":      d.ticket,
                "position_id": d.position_id,
                "symbol":      d.symbol,
                "type":        type_map.get(d.type, str(d.type)),
                "volume":      d.volume,
                "price":       d.price,
                "profit":      round(d.profit, 2),
                "swap":        round(getattr(d, "swap", 0), 2),
                "commission":  round(getattr(d, "commission", 0), 2),
                "comment":     d.comment,
                "reason":      getattr(d, "reason", None),
                "time":        datetime.fromtimestamp(d.time).isoformat() if d.time else None,
            })
        return {"deals": sorted(result, key=lambda x: x["time"] or "", reverse=True)}
    except ImportError:
        return {"deals": []}
    except Exception as e:
        logger.error(f"History error: {e}")
        return {"deals": []}

@app.get("/api/trades/stats")
def get_trade_stats(
    hours: int = 24,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
):
    positions = mt5_service.get_open_positions() if mt5_service.connected else []
    floating = round(sum(p.get("profit", 0) for p in positions), 2)

    wins = losses = total_profit = 0
    try:
        import MetaTrader5 as mt5
        now = datetime.now()

        if from_date:
            from_dt = datetime.fromisoformat(from_date)
        else:
            from_dt = now - timedelta(hours=hours)

        to_dt = datetime.fromisoformat(to_date).replace(hour=23, minute=59, second=59) if to_date else now

        deals = mt5.history_deals_get(from_dt, to_dt)
        if deals:
            for d in deals:
                if getattr(d, "entry", -1) != 0 and d.profit != 0:
                    net = d.profit + getattr(d, "swap", 0) + getattr(d, "commission", 0)
                    if net > 0:
                        wins += 1
                    else:
                        losses += 1
                    total_profit += net
    except Exception:
        pass

    total_closed = wins + losses
    win_rate = round(wins / total_closed * 100) if total_closed else 0
    return {
        "open_trades":     len(positions),
        "closed_trades":   total_closed,
        "wins":            wins,
        "losses":          losses,
        "win_rate":        win_rate,
        "total_profit":    round(total_profit, 2),
        "floating_profit": floating,
    }

@app.post("/api/trades/{ticket}/close")
def close_trade_by_ticket(ticket: int):
    positions = mt5_service.get_open_positions()
    pos = next((p for p in positions if p["ticket"] == ticket), None)
    if not pos:
        raise HTTPException(404, "Position not found in MT5")
    return mt5_service.close_trade(ticket, pos["symbol"], pos["type"], pos["volume"])

@app.post("/api/trades/close_all")
def close_all():
    positions = mt5_service.get_open_positions()
    closed = failed = 0
    for pos in positions:
        r = mt5_service.close_trade(pos["ticket"], pos["symbol"], pos["type"], pos["volume"])
        if r["success"]:
            closed += 1
        else:
            failed += 1
    return {"closed": closed, "failed": failed}

@app.delete("/api/trades/pending/{ticket}")
def cancel_pending(ticket: int):
    return mt5_service.cancel_pending_order(ticket)

@app.post("/api/trades/cancel_all_pending")
def cancel_all_pending():
    orders = mt5_service.get_pending_orders()
    cancelled = failed = 0
    for o in orders:
        r = mt5_service.cancel_pending_order(o["ticket"])
        if r["success"]:
            cancelled += 1
        else:
            failed += 1
    return {"cancelled": cancelled, "failed": failed}

# ── Dashboard ──────────────────────────────────────────────────────────────────
@app.get("/api/dashboard")
def get_dashboard():
    account = mt5_service.get_account_info() if mt5_service.connected else {}
    positions = mt5_service.get_open_positions() if mt5_service.connected else []
    channels = load_channels()
    return {
        "mt5":              {"connected": mt5_service.connected, **account},
        "telegram":         {"connected": telegram_service.running,
                             "monitored_channels": sum(1 for c in channels if c.get("is_active", True))},
        "open_positions":   len(positions),
        "floating_pnl":     round(sum(p.get("profit", 0) for p in positions), 2),
        "recent_signals":   list(reversed(purge_signals()))[:10],
    }

# ── Telegram dialogs (for channel discovery) ───────────────────────────────────
@app.get("/api/telegram/dialogs")
async def get_dialogs():
    return await telegram_service.get_dialogs()

# ── Telegram channel history ────────────────────────────────────────────────────
@app.get("/api/telegram/history")
async def get_channel_history(channel: str, limit: int = 100):
    if not telegram_service.running or not telegram_service.client:
        raise HTTPException(400, "Telegram not connected — check Connections page")
    try:
        # Try to join the channel first (silently skip errors)
        try:
            from telethon.tl.functions.channels import JoinChannelRequest
            await telegram_service.client(JoinChannelRequest(channel))
        except Exception:
            pass  # already member, private, or not a channel — proceed anyway

        messages = []
        async for msg in telegram_service.client.iter_messages(channel, limit=limit):
            text = (getattr(msg, "text", None) or getattr(msg, "message", None) or "").strip()
            if len(text) < 3:
                continue
            parsed = parse_signal(text)
            messages.append({
                "id":          msg.id,
                "date":        msg.date.isoformat() if msg.date else None,
                "text":        text,
                "parsed_ok":   parsed.parsed_ok,
                "symbol":      parsed.symbol,
                "action":      parsed.action,
                "entry_price": parsed.entry_price,
                "sl":          parsed.sl,
                "tp1":         parsed.tp1,
                "tp2":         parsed.tp2,
                "tp3":         parsed.tp3,
                "tp4":         parsed.tp4,
                "tp5":         parsed.tp5,
            })
        return {"channel": channel, "count": len(messages), "messages": messages}
    except Exception as e:
        logger.error(f"History fetch error for {channel}: {e}", exc_info=True)
        raise HTTPException(400, str(e))

# ── Serve React frontend (must be last) ────────────────────────────────────────
if getattr(_sys, "frozen", False):
    STATIC_DIR = Path(getattr(_sys, "_MEIPASS", "")) / "static"
else:
    STATIC_DIR = Path(__file__).parent / "static"

if STATIC_DIR.exists():
    app.mount("/assets", StaticFiles(directory=str(STATIC_DIR / "assets")), name="assets")

@app.get("/{full_path:path}", include_in_schema=False)
async def serve_spa(full_path: str):
    if not STATIC_DIR.exists():
        return {"detail": "Frontend not built. Run: cd frontend && npm run build"}
    # Serve existing static files (favicon, manifest, etc.)
    candidate = STATIC_DIR / full_path
    if candidate.is_file():
        return FileResponse(str(candidate))
    # Fallback: return index.html for all React Router paths
    return FileResponse(str(STATIC_DIR / "index.html"))
