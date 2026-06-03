"""
MetaTrader 5 service — connect, place orders, manage trades.
MT5 must be installed and logged in on the same Windows machine.
"""
import asyncio
import logging
from datetime import datetime
from typing import Optional
from config import settings

logger = logging.getLogger(__name__)

try:
    import MetaTrader5 as mt5
    MT5_AVAILABLE = True
except ImportError:
    MT5_AVAILABLE = False
    logger.warning("MetaTrader5 package not installed — running in DEMO mode")


class MT5Service:
    def __init__(self):
        self.connected = False
        self.account_info = {}

    def connect(self, login: int = None, password: str = None, server: str = None) -> bool:
        _login = login if login is not None else (settings.MT5_LOGIN or 0)
        _password = password if password is not None else settings.MT5_PASSWORD
        _server = server if server is not None else settings.MT5_SERVER

        if not MT5_AVAILABLE:
            logger.warning("MT5 not available, demo mode active")
            self.connected = True
            self.account_info = {
                "login": _login or 12345678, "server": _server or "Demo-Server",
                "balance": 10000.0, "equity": 10000.0,
                "margin": 0.0, "free_margin": 10000.0,
                "profit": 0.0, "currency": "USD", "leverage": 100,
                "name": "Demo Account"
            }
            return True

        if not mt5.initialize(
            login=_login,
            password=_password,
            server=_server,
        ):
            logger.error(f"MT5 initialize failed: {mt5.last_error()}")
            return False

        info = mt5.account_info()
        if info is None:
            logger.error("Could not get MT5 account info")
            return False

        self.connected = True
        self.account_info = {
            "login": info.login,
            "server": info.server,
            "balance": info.balance,
            "equity": info.equity,
            "margin": info.margin,
            "free_margin": info.margin_free,
            "profit": info.profit,
            "currency": info.currency,
            "leverage": info.leverage,
            "name": info.name,
        }
        logger.info(f"MT5 connected: {info.login} @ {info.server}")
        return True

    def disconnect(self):
        if MT5_AVAILABLE and self.connected:
            mt5.shutdown()
        self.connected = False

    def get_account_info(self) -> dict:
        if not MT5_AVAILABLE:
            return self.account_info
        if not self.connected:
            return {}
        info = mt5.account_info()
        if not info:
            return self.account_info
        self.account_info = {
            "login": info.login,
            "server": info.server,
            "balance": info.balance,
            "equity": info.equity,
            "margin": info.margin,
            "free_margin": info.margin_free,
            "profit": info.profit,
            "currency": info.currency,
            "leverage": info.leverage,
            "name": info.name,
        }
        return self.account_info

    def get_symbol_info(self, symbol: str) -> Optional[dict]:
        if not MT5_AVAILABLE:
            return {"bid": 4560.0, "ask": 4560.5, "digits": 2, "point": 0.01}
        info = mt5.symbol_info(symbol)
        if info is None:
            # Try with suffix (e.g., XAUUSD.a, XAUUSD+)
            for suffix in [".a", ".", "+", "m"]:
                info = mt5.symbol_info(symbol + suffix)
                if info:
                    break
        if info is None:
            return None
        return {"bid": info.bid, "ask": info.ask, "digits": info.digits, "point": info.point, "name": info.name}

    def _sanitize_stops(self, symbol: str, order_type: str, price: float,
                        sl: Optional[float], tp: Optional[float]):
        """Drop SL/TP values that would cause Retcode 10016 (invalid stops)."""
        sym_info = mt5.symbol_info(symbol)
        if not sym_info:
            return sl, tp

        stops_pts = sym_info.trade_stops_level  # in points
        min_dist = max(stops_pts, 10) * sym_info.point  # at least 10 points
        is_buy = order_type.upper() == "BUY"

        valid_sl, valid_tp = sl, tp

        if sl:
            if is_buy and sl >= price - min_dist:
                logger.warning(f"SL {sl} invalid for BUY@{price} (min_dist={min_dist:.5f}) — omitting SL")
                valid_sl = None
            elif not is_buy and sl <= price + min_dist:
                logger.warning(f"SL {sl} invalid for SELL@{price} (min_dist={min_dist:.5f}) — omitting SL")
                valid_sl = None

        if tp:
            if is_buy and tp <= price + min_dist:
                logger.warning(f"TP {tp} invalid for BUY@{price} (min_dist={min_dist:.5f}) — omitting TP")
                valid_tp = None
            elif not is_buy and tp >= price - min_dist:
                logger.warning(f"TP {tp} invalid for SELL@{price} (min_dist={min_dist:.5f}) — omitting TP")
                valid_tp = None

        return valid_sl, valid_tp

    def place_order(
        self,
        symbol: str,
        order_type: str,
        lot_size: float,
        entry_price: Optional[float],
        sl: Optional[float],
        tp: Optional[float],
        comment: str = "TG-Copier",
    ) -> dict:
        if not MT5_AVAILABLE:
            import random
            ticket = random.randint(10000000, 99999999)
            logger.info(f"[DEMO] Order placed: {order_type} {lot_size} {symbol} @ {entry_price} SL={sl} TP={tp} #{ticket}")
            return {"success": True, "ticket": ticket, "price": entry_price or 4560.0}

        if not self.connected:
            return {"success": False, "error": "MT5 not connected"}

        sym_info = mt5.symbol_info(symbol)
        if sym_info is None:
            return {"success": False, "error": f"Symbol {symbol} not found"}

        mt5.symbol_select(symbol, True)
        tick = mt5.symbol_info_tick(symbol)
        if tick is None:
            return {"success": False, "error": f"No tick data for {symbol} — market may be closed or symbol not subscribed"}

        is_buy = order_type.upper() == "BUY"
        current_price = tick.ask if is_buy else tick.bid

        # Decide: pending order or market order
        min_dist = max(sym_info.trade_stops_level, 5) * sym_info.point
        use_pending = (
            entry_price
            and entry_price > 0
            and abs(entry_price - current_price) > min_dist
        )

        if use_pending:
            # Place a pending order at the exact signal entry price
            if is_buy:
                mt5_type = mt5.ORDER_TYPE_BUY_LIMIT if entry_price < current_price else mt5.ORDER_TYPE_BUY_STOP
            else:
                mt5_type = mt5.ORDER_TYPE_SELL_LIMIT if entry_price > current_price else mt5.ORDER_TYPE_SELL_STOP

            order_price = round(entry_price, sym_info.digits)
            sl, tp = self._sanitize_stops(symbol, order_type, order_price, sl, tp)
            type_names = {
                mt5.ORDER_TYPE_BUY_LIMIT: "BUY LIMIT",
                mt5.ORDER_TYPE_SELL_LIMIT: "SELL LIMIT",
                mt5.ORDER_TYPE_BUY_STOP: "BUY STOP",
                mt5.ORDER_TYPE_SELL_STOP: "SELL STOP",
            }
            logger.info(
                f"Pending {type_names.get(mt5_type, mt5_type)} order at {order_price} "
                f"(current={current_price:.{sym_info.digits}f}, diff={abs(entry_price-current_price):.{sym_info.digits}f})"
            )
            request = {
                "action": mt5.TRADE_ACTION_PENDING,
                "symbol": symbol,
                "volume": lot_size,
                "type": mt5_type,
                "price": order_price,
                "sl": sl or 0.0,
                "tp": tp or 0.0,
                "magic": settings.MAGIC_NUMBER,
                "comment": comment,
                "type_time": mt5.ORDER_TIME_GTC,
            }
        else:
            # Market order — adjust SL to preserve pip-distance from actual fill price
            mt5_type = mt5.ORDER_TYPE_BUY if is_buy else mt5.ORDER_TYPE_SELL
            price = current_price

            if sl and entry_price and entry_price > 0 and abs(entry_price - price) > sym_info.point:
                sl_distance = abs(entry_price - sl)
                adjusted_sl = round(
                    price - sl_distance if is_buy else price + sl_distance,
                    sym_info.digits,
                )
                logger.info(
                    f"SL adjusted {sl} → {adjusted_sl} "
                    f"(signal_entry={entry_price}, fill={price:.{sym_info.digits}f})"
                )
                sl = adjusted_sl

            sl, tp = self._sanitize_stops(symbol, order_type, price, sl, tp)
            request = {
                "action": mt5.TRADE_ACTION_DEAL,
                "symbol": symbol,
                "volume": lot_size,
                "type": mt5_type,
                "price": price,
                "sl": sl or 0.0,
                "tp": tp or 0.0,
                "deviation": 20,
                "magic": settings.MAGIC_NUMBER,
                "comment": comment,
                "type_time": mt5.ORDER_TIME_GTC,
                "type_filling": mt5.ORDER_FILLING_IOC,
            }

        result = mt5.order_send(request)
        if result is None:
            return {"success": False, "error": str(mt5.last_error())}

        if result.retcode != mt5.TRADE_RETCODE_DONE:
            return {"success": False, "error": f"Retcode {result.retcode}: {result.comment}"}

        logger.info(f"Order placed: ticket={result.order} {order_type} {lot_size} {symbol} {'(pending)' if use_pending else '(market)'}")
        return {"success": True, "ticket": result.order, "price": result.price}

    def close_trade(self, ticket: int, symbol: str, action: str, lot_size: float) -> dict:
        if not MT5_AVAILABLE:
            logger.info(f"[DEMO] Close trade #{ticket}")
            return {"success": True}

        tick = mt5.symbol_info_tick(symbol)
        close_type = mt5.ORDER_TYPE_SELL if action == "BUY" else mt5.ORDER_TYPE_BUY
        price = tick.bid if action == "BUY" else tick.ask

        request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": symbol,
            "volume": lot_size,
            "type": close_type,
            "position": ticket,
            "price": price,
            "deviation": 20,
            "magic": settings.MAGIC_NUMBER,
            "comment": "TG-Copier-Close",
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": mt5.ORDER_FILLING_IOC,
        }
        result = mt5.order_send(request)
        if result and result.retcode == mt5.TRADE_RETCODE_DONE:
            return {"success": True}
        return {"success": False, "error": str(mt5.last_error())}

    def get_closed_trade_profit(self, ticket: int) -> Optional[float]:
        """Get realized P&L from MT5 deal history for a closed position."""
        if not MT5_AVAILABLE:
            import random
            return round(random.uniform(-5, 20), 2)
        from datetime import datetime, timedelta
        deals = mt5.history_deals_get(
            datetime(2020, 1, 1), datetime.now(), position=ticket
        )
        if deals:
            return round(sum(d.profit + d.swap + d.commission for d in deals), 2)
        return None

    def get_pending_orders(self) -> list[dict]:
        """Return all pending (unfilled) orders from MT5."""
        if not MT5_AVAILABLE:
            return []
        orders = mt5.orders_get()
        if not orders:
            return []
        type_names = {
            mt5.ORDER_TYPE_BUY_LIMIT: "BUY LIMIT",
            mt5.ORDER_TYPE_SELL_LIMIT: "SELL LIMIT",
            mt5.ORDER_TYPE_BUY_STOP: "BUY STOP",
            mt5.ORDER_TYPE_SELL_STOP: "SELL STOP",
            mt5.ORDER_TYPE_BUY_STOP_LIMIT: "BUY STOP LIMIT",
            mt5.ORDER_TYPE_SELL_STOP_LIMIT: "SELL STOP LIMIT",
        }
        return [
            {
                "ticket": o.ticket,
                "symbol": o.symbol,
                "type": type_names.get(o.type, str(o.type)),
                "volume": o.volume_current,
                "price": o.price_open,
                "sl": o.sl or None,
                "tp": o.tp or None,
                "comment": o.comment,
            }
            for o in orders
        ]

    def cancel_pending_order(self, ticket: int) -> dict:
        """Cancel (delete) a pending order."""
        if not MT5_AVAILABLE:
            logger.info(f"[DEMO] Cancel pending order #{ticket}")
            return {"success": True}
        request = {
            "action": mt5.TRADE_ACTION_REMOVE,
            "order": ticket,
        }
        result = mt5.order_send(request)
        if result and result.retcode == mt5.TRADE_RETCODE_DONE:
            return {"success": True}
        return {"success": False, "error": str(mt5.last_error())}

    def modify_trade_sl(self, ticket: int, symbol: str, sl: float, tp: Optional[float] = None) -> dict:
        """Modify stop-loss (and optionally TP) on an open position."""
        if not MT5_AVAILABLE:
            logger.info(f"[DEMO] Modify SL: #{ticket} SL={sl}")
            return {"success": True}
        request = {
            "action": mt5.TRADE_ACTION_SLTP,
            "symbol": symbol,
            "position": ticket,
            "sl": sl,
            "tp": tp or 0.0,
        }
        result = mt5.order_send(request)
        if result and result.retcode == mt5.TRADE_RETCODE_DONE:
            return {"success": True}
        return {"success": False, "error": str(mt5.last_error())}

    def get_open_positions(self, magic: Optional[int] = None) -> list[dict]:
        if not MT5_AVAILABLE:
            return []
        positions = mt5.positions_get()
        if positions is None:
            return []
        result = []
        for p in positions:
            if magic and p.magic != magic:
                continue
            result.append({
                "ticket": p.ticket,
                "symbol": p.symbol,
                "type": "BUY" if p.type == 0 else "SELL",
                "volume": p.volume,
                "open_price": p.price_open,
                "current_price": p.price_current,
                "sl": p.sl or None,
                "tp": p.tp or None,
                "profit": p.profit,
                "comment": p.comment,
                "magic": p.magic,
                "opened_at": datetime.fromtimestamp(p.time).isoformat() if p.time else None,
            })
        return result


mt5_service = MT5Service()
