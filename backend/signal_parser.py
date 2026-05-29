"""
Robust Telegram signal parser — handles any group format.

Common formats supported:
  GOLD BUY 4560 / TP1 4564 / TP2 4568 / SL 4547
  XAUUSD SELL 4558  ✅TP. 4554  ✅Sl. 4572
  GOLD SELL 4520/4525  TP 4517  TP 4515  SL 4538
  XAUUSD BUY @ 4560  T1: 4565  T2: 4570  S/L 4540
  GOLD SELL 4613  TARGET 1: 4609  STOP 4627
  TP 4495/4500/4505  SL 4477                 (slash-list TPs)
  TP¹ 4524  TP² 4521  SL_ 4572               (superscripts / underscore)
  Gold SEEL 4520  TP.4517  SL_4538            (typos / no space)
  #GOLD #SELL — All TARGET COMPLETED          (close signal)
"""
import re
import unicodedata as _ud
from dataclasses import dataclass
from typing import Optional


# ── Unicode normalisation ──────────────────────────────────────────────────────
_UNICODE_TO_ASCII = str.maketrans({
    # Greek look-alikes
    'Α': 'A', 'Β': 'B', 'Ε': 'E', 'Ζ': 'Z', 'Η': 'H',
    'Ι': 'I', 'Κ': 'K', 'Μ': 'M', 'Ν': 'N', 'Ο': 'O',
    'Ρ': 'P', 'Τ': 'T', 'Χ': 'X', 'Υ': 'Y',
    'α': 'a', 'β': 'b', 'ε': 'e', 'η': 'h', 'ι': 'i',
    'κ': 'k', 'μ': 'm', 'ν': 'n', 'ο': 'o', 'ρ': 'p',
    'τ': 't', 'χ': 'x', 'υ': 'y',
    # Cyrillic look-alikes
    'А': 'A', 'В': 'B', 'С': 'C', 'Е': 'E', 'Н': 'H',
    'К': 'K', 'М': 'M', 'О': 'O', 'Р': 'R', 'Т': 'T',
    'Х': 'X', 'У': 'Y',
    # Superscript digits — TP¹ TP² TP³ etc.
    '¹': '1', '²': '2', '³': '3', '⁴': '4', '⁵': '5',
    '⁶': '6', '⁷': '7', '⁸': '8', '⁹': '9',
})

# ── Universal separator ────────────────────────────────────────────────────────
# Matches whitespace + up to 2 separator chars (handles "--", "::", etc.)
# Covers: "SL: 4540"  "SL. 4540"  "SL_ 4540"  "SL-- 4540"  "TP2 -- 4565"
_SEP = r"\s*[:\-=._/|,]{0,2}\s*"

# ── Symbol map ─────────────────────────────────────────────────────────────────
SYMBOL_MAP = {
    "GOLD": "XAUUSD", "XAUUSD": "XAUUSD",
    "SILVER": "XAGUSD", "XAGUSD": "XAGUSD",
    "OIL": "XTIUSD", "CRUDE": "XTIUSD", "WTI": "XTIUSD",
    "EURUSD": "EURUSD", "GBPUSD": "GBPUSD",
    "USDJPY": "USDJPY", "USDCHF": "USDCHF",
    "AUDUSD": "AUDUSD", "NZDUSD": "NZDUSD", "USDCAD": "USDCAD",
    "EURGBP": "EURGBP", "EURJPY": "EURJPY", "GBPJPY": "GBPJPY",
    "EURAUD": "EURAUD", "EURCAD": "EURCAD", "EURCHF": "EURCHF",
    "GBPAUD": "GBPAUD", "GBPCAD": "GBPCAD", "GBPCHF": "GBPCHF",
    "AUDJPY": "AUDJPY", "CADJPY": "CADJPY", "CHFJPY": "CHFJPY",
    "NASDAQ": "NAS100", "NAS100": "NAS100", "NDX": "NAS100",
    "US30": "US30", "DOW": "US30", "DJI": "US30",
    "SP500": "SPX500", "SPX": "SPX500", "SPX500": "SPX500",
    "BTC": "BTCUSD", "BITCOIN": "BTCUSD", "BTCUSD": "BTCUSD",
    "ETH": "ETHUSD", "ETHEREUM": "ETHUSD", "ETHUSD": "ETHUSD",
    "USOIL": "XTIUSD", "BRENT": "XBRUSD",
}

# ── Close / update keywords ────────────────────────────────────────────────────
CLOSE_KEYWORDS = [
    "all target", "target completed", "target achieved",
    "tp hit", "tp reached", "tp achieved",
    "close all", "close now", "close trade", "manual close",
    "be safe", "book profit",
    "sl hit", "stop hit", "stopped out",
    "move sl", "trail sl", "breakeven",
]

_UPDATE_PATTERNS = [
    r"TP\s*\d+\s+HIT", r"TP\s*\d+\s+ACHIEVED",
    r"\d+\+?\s*PIPS?\s+PROFIT", r"TARGET\s+\d+\s+HIT",
    r"SL\s+HIT", r"PROFIT\s+BOOKED", r"RUNNING\s+IN\s+PROFIT",
    r"PARTIAL\s+CLOSE", r"PIPS\s+SECURED",
    # "##XAUUSD SELL 4522 DONE" — channel result announcements
    r"(?:BUY|SELL)\s+[\d.,]+\s+DONE\b",
    r"\bDONE\b.*(?:BUY|SELL)",   # "DONE — SELL 4522"
    r"##\w+",                     # ## prefix = result/update broadcast
]

# ── Entry patterns ─────────────────────────────────────────────────────────────
_ACT = r"(?:BUY+|SELL+|SEEL|LONG|SHORT)"   # covers BUY/BUYNOW typos, SELL/SELLL, etc.

_ENTRY_PATTERNS = [
    # Direction immediately followed by price (handles typos: SEEL, SELLL, etc.)
    _ACT + r"\s+(?:NOW\s+|LIMIT\s+|STOP\s+|ZONE\s+)?@?\s*([\d.,]+)",
    # "NOW SELL 4543" / "$GOLD NOW Selll 4543"
    r"NOW\s+" + _ACT + r"\s+(?:@\s*)?([\d.,]+)",
    r"@\s*([\d.,]+)",                          # @ 4560
    r"\bENTRY\b" + _SEP + r"([\d.,]+)",       # ENTRY: 4560 / ENTRY. 4560
    r"\bEP\b"    + _SEP + r"([\d.,]+)",       # EP: 4560
    r"\bOPEN\b"  + _SEP + r"([\d.,]+)",       # OPEN: 4560
    r"\bPRICE\b" + _SEP + r"([\d.,]+)",       # PRICE: 4560
    # Direction + symbol words + price range: "SELL GOLD XAUUSD 4690/4695"
    _ACT + r"\b[^@\d\n]{1,40}([\d.,]+)/[\d.,]+",
    # Direction + symbol words + plain price: "SELL GOLD XAUUSD 4690" (last resort)
    _ACT + r"\b[^@\d\n]{1,40}([\d.,]+)",
]

# ── TP patterns per level ──────────────────────────────────────────────────────
def _tp_pattern_for(n: int) -> str:
    # Matches: TP1, T1, TARGET 1, TP 1 — with any separator before the price
    return rf"(?:TP|T|TARGET)\s*{n}" + _SEP + r"([\d.,]+)"

# ── SL patterns ────────────────────────────────────────────────────────────────
_SL_PATTERNS = [
    r"\bSL"        + _SEP + r"([\d.,]+)",   # SL / SL: / SL. / SL_ / SL/
    r"\bS[/._]L"   + _SEP + r"([\d.,]+)",   # S/L  S.L  S_L
    r"\bSTOP\s*LOSS" + _SEP + r"([\d.,]+)", # STOP LOSS
    r"\bSTOPLOSS"  + _SEP + r"([\d.,]+)",  # STOPLOSS
    r"\bSTOP"      + _SEP + r"([\d.,]+)",   # STOP 4572
]


# ── Mathematical / Fullwidth Unicode → ASCII ───────────────────────────────────
_DIGIT_WORDS = {
    'ZERO': '0', 'ONE': '1', 'TWO': '2', 'THREE': '3', 'FOUR': '4',
    'FIVE': '5', 'SIX': '6', 'SEVEN': '7', 'EIGHT': '8', 'NINE': '9',
}

def _math_to_ascii(ch: str) -> str:
    """
    Convert Mathematical Bold/Italic/Script/Fraktur and Fullwidth Unicode
    variants to plain ASCII using the Unicode character name.
    e.g. 𝐆→G  𝐓𝐏𝟏→TP1  𝐒𝐄𝐋𝐋→SELL  Ａ→A
    """
    try:
        name = _ud.name(ch, '')
        # Capital letter: "MATHEMATICAL BOLD CAPITAL G" → G
        for marker in ('CAPITAL LETTER ', 'CAPITAL '):
            if marker in name:
                letter = name.split(marker)[-1].strip()
                if len(letter) == 1 and letter.isalpha():
                    return letter
        # Small letter: "MATHEMATICAL BOLD SMALL G" → g
        for marker in ('SMALL LETTER ', 'SMALL '):
            if marker in name:
                letter = name.split(marker)[-1].strip()
                if len(letter) == 1 and letter.isalpha():
                    return letter
        # Digit: "MATHEMATICAL BOLD DIGIT ONE" → 1  or  "DIGIT 5" → 5
        if 'DIGIT ' in name:
            word = name.split('DIGIT ')[-1].strip()
            if word in _DIGIT_WORDS:
                return _DIGIT_WORDS[word]
            if len(word) == 1 and word.isdigit():
                return word
    except Exception:
        pass
    return ''


# ── Helpers ────────────────────────────────────────────────────────────────────
def _clean(text: str) -> str:
    # Known look-alikes (Greek, Cyrillic, superscript digits)
    text = text.translate(_UNICODE_TO_ASCII)
    # Smart-map remaining non-ASCII: Mathematical Bold/Italic/Script etc.
    out = []
    for ch in text:
        if ord(ch) < 128:
            out.append(ch)
        else:
            out.append(_math_to_ascii(ch))
    text = ''.join(out)
    # Keep word chars, whitespace, and separator chars used in signal formats
    text = re.sub(r"[^\w\s#@.:+\-/|,_]", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.upper().strip()


def _parse_price(raw: str) -> Optional[float]:
    try:
        v = float(raw.strip().replace(",", "."))
        # Sanity: prices must be positive and not look like a year/count
        return v if v > 0 else None
    except (ValueError, AttributeError):
        return None


def _first_match(patterns: list, text: str) -> Optional[float]:
    for pat in patterns:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            val = _parse_price(m.group(1))
            if val:
                return val
    return None


def _find_symbol(text: str) -> str:
    for key, val in SYMBOL_MAP.items():
        if re.search(r"(?:^|[\s#/])(" + re.escape(key) + r")(?:[\s/]|$)", text):
            return val
    # Generic 6-letter forex pair fallback
    m = re.search(r"\b([A-Z]{6})\b", text)
    if m and m.group(1) in SYMBOL_MAP:
        return SYMBOL_MAP[m.group(1)]
    return ""


def _find_action(text: str) -> str:
    if re.search(r"\bBUYNOW\b",  text): return "BUY"
    if re.search(r"\bSELLNOW\b", text): return "SELL"
    if re.search(r"\bBUY\b|\bLONG\b",                       text): return "BUY"
    if re.search(r"\bSELL+\b|\bSEEL\b|\bSHORT\b|\bSEL\b", text): return "SELL"
    return ""


def _is_close_signal(text: str) -> bool:
    lower = text.lower()
    return any(kw in lower for kw in CLOSE_KEYWORDS)


def _kw_pattern(keyword: str, default_pattern: str) -> str:
    if keyword and keyword.strip():
        esc = re.escape(keyword.strip().upper())
        return r"\b" + esc + _SEP + r"([\d.,]+)"
    return default_pattern


# ── TP extraction ──────────────────────────────────────────────────────────────
def _extract_tp_level(n: int, kw_override: str, clean: str) -> Optional[float]:
    if kw_override:
        val = _first_match([_kw_pattern(kw_override, "")], clean)
        if val:
            return val
    return _first_match([_tp_pattern_for(n)], clean)


def _extract_bare_tps(clean: str) -> list[float]:
    """
    Collect bare TP prices (no level number) in document order.
    Handles repeated lines (TP 4495, TP. 4500) and slash-lists (TP 4495/4500/4505).
    """
    prices: list[float] = []

    # Slash-list on one line: TP 4495/4500/4505
    # NOTE: (?![1-9]) must come BEFORE \s* so the lookahead fires at the char
    #       immediately after "TP", not after whitespace has been consumed.
    slash_m = re.search(
        r"\bTP(?![1-9])\s*[:\-=._/|,]{0,2}\s*([\d.,]+(?:/[\d.,]+)+)", clean
    )
    if slash_m:
        for part in slash_m.group(1).split("/"):
            v = _parse_price(part)
            if v:
                prices.append(v)
        return prices

    # Individual bare TPs: "TP 4686"  "TP. 4682"  "TP-- 4678"
    for m in re.finditer(r"\bTP(?![1-9])" + r"\s*" + _SEP + r"([\d.,]+)", clean):
        v = _parse_price(m.group(1))
        if v:
            prices.append(v)
    return prices


def _extract_target_list(clean: str) -> list[float]:
    """
    Fallback: comma/slash separated prices after TARGET or TARGETS keyword.
    e.g.  'TARGET: 4525, 4530, 4535'  or  'TARGETS 4525/4530/4535'
    """
    # Use [\d.]+ (no comma) so the comma acts only as delimiter, not part of price
    m = re.search(
        r"\bTARGETS?" + _SEP + r"([\d.]+(?:\s*[,/]\s*[\d.]+)+)", clean
    )
    if m:
        return [v for part in re.split(r"[,/]", m.group(1))
                if (v := _parse_price(part.strip()))]
    return []


# ── Public API ─────────────────────────────────────────────────────────────────
@dataclass
class ParsedSignal:
    symbol: str = ""
    action: str = ""
    entry_price: Optional[float] = None
    sl: Optional[float] = None
    sl_pips: Optional[int] = None      # populated when SL is "X pips" not a price
    tp1: Optional[float] = None
    tp2: Optional[float] = None
    tp3: Optional[float] = None
    tp4: Optional[float] = None
    tp5: Optional[float] = None
    parsed_ok: bool = False
    notes: str = ""

    def tp_levels(self) -> list[float]:
        return [t for t in [self.tp1, self.tp2, self.tp3, self.tp4, self.tp5] if t]


def is_update_message(raw_text: str) -> bool:
    clean = _clean(raw_text)
    return any(re.search(p, clean) for p in _UPDATE_PATTERNS)


def parse_signal(raw_text: str, keywords: dict = None) -> ParsedSignal:
    """
    Parse a raw Telegram signal message into a structured ParsedSignal.

    Optional `keywords` dict lets you override label detection per channel:
      { "entry": "EP", "tp1": "Target 1", "sl": "Stop" ... }
    """
    sig = ParsedSignal()
    clean = _clean(raw_text)
    kw = {k: (v or "").strip() for k, v in (keywords or {}).items()}

    # ── Close / update? ────────────────────────────────────────────────────────
    if _is_close_signal(raw_text.lower()):
        sig.symbol = _find_symbol(clean)
        sig.action = "CLOSE"
        sig.parsed_ok = bool(sig.symbol)
        sig.notes = "Close/target-hit signal"
        return sig

    # ── Symbol & action ────────────────────────────────────────────────────────
    sig.symbol = _find_symbol(clean)
    sig.action = _find_action(clean)

    if not sig.symbol or not sig.action:
        sig.notes = f"Could not detect symbol={sig.symbol!r} action={sig.action!r}"
        return sig

    # ── Entry price ────────────────────────────────────────────────────────────
    entry_kw = kw.get("entry", "")
    if entry_kw:
        sig.entry_price = _first_match([_kw_pattern(entry_kw, "")], clean)
    else:
        sig.entry_price = _first_match(_ENTRY_PATTERNS, clean)

    # ── TP levels (numbered: TP1, T1, TARGET 1 …) ─────────────────────────────
    for i in range(1, 6):
        val = _extract_tp_level(i, kw.get(f"tp{i}", ""), clean)
        if val:
            setattr(sig, f"tp{i}", val)

    # ── TP fallback 1: bare TP lines / slash-list ──────────────────────────────
    if not sig.tp1 and not any(kw.get(f"tp{i}") for i in range(1, 6)):
        bare = _extract_bare_tps(clean)
        for attr, price in zip(["tp1", "tp2", "tp3", "tp4", "tp5"], bare[:5]):
            setattr(sig, attr, price)

    # ── TP fallback 2: "TARGETS: 4525, 4530, 4535" ────────────────────────────
    if not sig.tp1:
        tlist = _extract_target_list(clean)
        for attr, price in zip(["tp1", "tp2", "tp3", "tp4", "tp5"], tlist[:5]):
            setattr(sig, attr, price)

    # ── SL ─────────────────────────────────────────────────────────────────────
    sl_kw = kw.get("sl", "")
    if sl_kw:
        sig.sl = _first_match([_kw_pattern(sl_kw, "")], clean)
    else:
        sig.sl = _first_match(_SL_PATTERNS, clean)

    # ── SL fallback: detect "100 PIPS" when no numeric SL given ───────────────
    # e.g. "❤️SL -- PREMIUM ... make sl as 100 pips"
    if not sig.sl:
        pip_m = re.search(r"\b(\d+)\s*PIPS?\b", clean)
        if pip_m:
            sig.sl_pips = int(pip_m.group(1))
            sig.notes += f" SL={sig.sl_pips}pips(computed)"

    sig.parsed_ok = bool(sig.symbol and sig.action)
    return sig
