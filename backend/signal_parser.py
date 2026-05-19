"""
Parses raw Telegram signal text into structured trade data.
Handles formats like:
  GOLD BUY NOW 4560 / TP1 4564 / SL 4547
  #XAUUSD #SELL — All TARGET COMPLETED
"""
import re
from dataclasses import dataclass, field
from typing import Optional


SYMBOL_MAP = {
    "GOLD": "XAUUSD",
    "XAUUSD": "XAUUSD",
    "SILVER": "XAGUSD",
    "XAGUSD": "XAGUSD",
    "OIL": "XTIUSD",
    "CRUDE": "XTIUSD",
    "EURUSD": "EURUSD",
    "GBPUSD": "GBPUSD",
    "USDJPY": "USDJPY",
    "USDCHF": "USDCHF",
    "AUDUSD": "AUDUSD",
    "NZDUSD": "NZDUSD",
    "USDCAD": "USDCAD",
    "EURGBP": "EURGBP",
    "EURJPY": "EURJPY",
    "GBPJPY": "GBPJPY",
    "NASDAQ": "NAS100",
    "NAS100": "NAS100",
    "US30": "US30",
    "DOW": "US30",
    "SP500": "SPX500",
    "BTC": "BTCUSD",
    "BITCOIN": "BTCUSD",
    "ETH": "ETHUSD",
}

CLOSE_KEYWORDS = [
    "all target", "target completed", "target achieved", "tp hit", "tp reached",
    "close all", "close now", "manual close", "be safe", "book profit",
    "sl hit", "stop hit", "stopped out", "move sl", "trail sl",
]

# Patterns that identify "TP/SL hit" update messages — not new trade signals
_UPDATE_PATTERNS = [
    r"TP\s*\d+\s+HIT",
    r"TP\s*\d+\s+ACHIEVED",
    r"\d+\+?\s*PIPS?\s+PROFIT",
    r"TARGET\s+\d+\s+HIT",
    r"SL\s+HIT",
    r"PROFIT\s+BOOKED",
    r"RUNNING\s+IN\s+PROFIT",
    r"PARTIAL\s+CLOSE",
    r"PIPS\s+SECURED",
]


def is_update_message(raw_text: str) -> bool:
    """Return True for 'TP hit / profit / SL hit' announcements that are not new signals."""
    clean = _clean(raw_text)
    return any(re.search(p, clean) for p in _UPDATE_PATTERNS)


@dataclass
class ParsedSignal:
    symbol: str = ""
    action: str = ""          # BUY, SELL, CLOSE, UPDATE_SL
    entry_price: Optional[float] = None
    sl: Optional[float] = None
    tp1: Optional[float] = None
    tp2: Optional[float] = None
    tp3: Optional[float] = None
    tp4: Optional[float] = None
    tp5: Optional[float] = None
    parsed_ok: bool = False
    notes: str = ""

    def tp_levels(self) -> list[float]:
        return [t for t in [self.tp1, self.tp2, self.tp3, self.tp4, self.tp5] if t]


def _clean(text: str) -> str:
    # Remove bold unicode letters, replace with ASCII
    text = text.encode("ascii", "ignore").decode("ascii")
    # Remove emoji and special chars but keep numbers, letters, #
    text = re.sub(r"[^\w\s#@.:+\-/]", " ", text)
    return text.upper().strip()


def _find_symbol(text: str) -> str:
    for key, val in SYMBOL_MAP.items():
        pattern = r"(?:^|[\s#])(" + re.escape(key) + r")(?:[\s/]|$)"
        if re.search(pattern, text):
            return val
    # Try generic forex pattern
    m = re.search(r"\b([A-Z]{6})\b", text)
    if m and m.group(1) in SYMBOL_MAP:
        return SYMBOL_MAP[m.group(1)]
    return ""


def _find_action(text: str) -> str:
    if re.search(r"\bBUY\b", text):
        return "BUY"
    if re.search(r"\bSELL\b", text):
        return "SELL"
    return ""


def _is_close_signal(text: str) -> bool:
    lower = text.lower()
    return any(kw in lower for kw in CLOSE_KEYWORDS)


def _extract_price(pattern: str, text: str) -> Optional[float]:
    m = re.search(pattern, text, re.IGNORECASE)
    if m:
        try:
            return float(m.group(1).replace(",", "."))
        except ValueError:
            pass
    return None


def _kw_pattern(keyword: str, default_pattern: str) -> str:
    """Return a regex pattern using custom keyword if provided, else the default."""
    if keyword and keyword.strip():
        esc = re.escape(keyword.strip().upper())
        return rf"\b{esc}\s*[:\-]?\s*([\d.,]+)"
    return default_pattern


def parse_signal(raw_text: str, keywords: dict = None) -> ParsedSignal:
    """
    Parse a raw Telegram signal text into a ParsedSignal.

    keywords dict (all optional, empty string = use default):
      entry, tp1, tp2, tp3, tp4, tp5, sl
    """
    sig = ParsedSignal()
    clean = _clean(raw_text)
    kw = {k: (v or "").strip() for k, v in (keywords or {}).items()}

    # Check for close/update signal first
    if _is_close_signal(raw_text.lower()):
        sig.symbol = _find_symbol(clean)
        sig.action = "CLOSE"
        sig.parsed_ok = bool(sig.symbol)
        sig.notes = "Close/target-hit signal"
        return sig

    sig.symbol = _find_symbol(clean)
    sig.action = _find_action(clean)

    if not sig.symbol or not sig.action:
        sig.notes = f"Could not detect symbol={sig.symbol!r} action={sig.action!r}"
        return sig

    # Entry price
    entry_kw = kw.get("entry", "")
    if entry_kw:
        sig.entry_price = _extract_price(_kw_pattern(entry_kw, ""), clean)
    else:
        sig.entry_price = (
            _extract_price(r"(?:BUY|SELL)\s+(?:NOW\s+)?@?\s*([\d.,]+)", clean)
            or _extract_price(r"@\s*([\d.,]+)", clean)
            or _extract_price(r"ENTRY\s*[:\-]?\s*([\d.,]+)", clean)
        )

    # TP levels — use custom keyword if set, else default pattern
    sig.tp1 = _extract_price(_kw_pattern(kw.get("tp1",""), r"TP\s*1\s*[:\-]?\s*([\d.,]+)"), clean)
    sig.tp2 = _extract_price(_kw_pattern(kw.get("tp2",""), r"TP\s*2\s*[:\-]?\s*([\d.,]+)"), clean)
    sig.tp3 = _extract_price(_kw_pattern(kw.get("tp3",""), r"TP\s*3\s*[:\-]?\s*([\d.,]+)"), clean)
    sig.tp4 = _extract_price(_kw_pattern(kw.get("tp4",""), r"TP\s*4\s*[:\-]?\s*([\d.,]+)"), clean)
    sig.tp5 = _extract_price(_kw_pattern(kw.get("tp5",""), r"TP\s*5\s*[:\-]?\s*([\d.,]+)"), clean)

    # Fallback: bare "TP" with no number (only if no custom tp1 keyword and nothing found)
    if not sig.tp1 and not kw.get("tp1"):
        sig.tp1 = _extract_price(r"\bTP\s*[:\-]?\s*([\d.,]+)", clean)

    # SL
    sl_kw = kw.get("sl", "")
    sig.sl = _extract_price(_kw_pattern(sl_kw, r"\bSL\s*[:\-]?\s*([\d.,]+)"), clean)
    if not sig.sl and not sl_kw:
        sig.sl = _extract_price(r"STOP\s*(?:LOSS)?\s*[:\-]?\s*([\d.,]+)", clean)

    sig.parsed_ok = bool(sig.symbol and sig.action)
    return sig
