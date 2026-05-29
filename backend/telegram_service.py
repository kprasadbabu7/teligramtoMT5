"""
Telegram client using Telethon — monitors channels and processes signals.
"""
import asyncio
import logging
from typing import Optional, Callable
from config import settings
from signal_parser import parse_signal, is_update_message

logger = logging.getLogger(__name__)

try:
    from telethon import TelegramClient, events
    from telethon.tl.functions.channels import JoinChannelRequest
    from telethon.errors import UserAlreadyParticipantError, ChannelPrivateError
    TELETHON_AVAILABLE = True
except ImportError:
    TELETHON_AVAILABLE = False
    logger.warning("Telethon not installed")


def _normalize_id(cid: str) -> str:
    """Strip -100 / - prefix so '3706822719', '-1003706822719', '-3706822719' all match."""
    s = str(cid).strip()
    if s.startswith("-100"):
        return s[4:]
    if s.startswith("-"):
        return s[1:]
    return s


def _strip_tg_url(s: str) -> str:
    """Strip https://t.me/, http://t.me/, t.me/ from a username string."""
    sl = s.lower()
    for prefix in ("https://t.me/", "http://t.me/", "t.me/"):
        if sl.startswith(prefix):
            return s[len(prefix):]
    return s


class TelegramService:
    def __init__(self):
        self.client: Optional[object] = None
        self.running = False
        self.message_callback: Optional[Callable] = None
        self._monitored_channels: set[str] = set()

    # ── startup ────────────────────────────────────────────────────────────────
    async def start(self, phone: str = None, api_id: int = None, api_hash: str = None) -> bool:
        if not TELETHON_AVAILABLE:
            logger.warning("Telethon not available — Telegram monitoring disabled")
            return False

        _api_id = api_id or settings.TELEGRAM_API_ID
        _api_hash = api_hash or settings.TELEGRAM_API_HASH
        _phone = phone or settings.TELEGRAM_PHONE

        if not _api_id or not _api_hash or not _phone:
            logger.error("Telegram credentials not set — add them in Connections page")
            return False

        self.client = TelegramClient(
            "session_copier",
            _api_id,
            _api_hash,
        )

        await self.client.start(phone=_phone)
        me = await self.client.get_me()
        logger.info(f"Telegram connected as: {me.username or me.phone}")

        @self.client.on(events.NewMessage)
        async def handler(event):
            try:
                chat = await event.get_chat()
                chat_username = (getattr(chat, "username", None) or "").lower()
                chat_id_raw   = str(chat.id)
                chat_id_norm  = _normalize_id(chat_id_raw)

                # Build lookup sets (all normalised to lowercase / stripped prefix)
                # Strip t.me/ URLs so "https://t.me/Chan" matches chat_username "chan"
                monitored_lower = {_strip_tg_url(c).lower() for c in self._monitored_channels}
                monitored_norm  = {_normalize_id(c) for c in self._monitored_channels}

                matched = (
                    chat_id_raw  in monitored_lower or
                    chat_id_norm in monitored_norm  or
                    (chat_username and chat_username in monitored_lower)
                )

                if not matched:
                    # Log at INFO so the user can see what channels ARE sending messages
                    logger.info(
                        f"Unmonitored message — id={chat_id_raw} "
                        f"username={chat_username or '(none)'} "
                        f"title={getattr(chat, 'title', '?')!r} — "
                        f"add this ID/username in Settings if you want to monitor it"
                    )
                    return

                # Accept both plain text and media captions
                raw_text = (event.raw_text or "").strip()
                if not raw_text:
                    raw_text = (getattr(event.message, "message", "") or "").strip()
                if len(raw_text) < 5:
                    logger.info(f"Skipped short/empty message from {chat_username or chat_id_raw}")
                    return

                # Skip TP-hit / profit update announcements
                if is_update_message(raw_text):
                    logger.info(f"Skipped update msg from {chat_username or chat_id_raw}: {raw_text[:60]}")
                    return

                logger.info(f"Signal received from {chat_username or chat_id_raw}: {raw_text[:80]}")

                parsed = parse_signal(raw_text)
                channel_info = {
                    "telegram_id": chat_id_raw,
                    "username":    chat_username,
                    "name":        getattr(chat, "title", chat_username),
                    "message_id":  event.message.id,
                }

                if self.message_callback:
                    await self.message_callback(raw_text, parsed, channel_info)

            except Exception as e:
                logger.error(f"Error handling message: {e}", exc_info=True)

        self.running = True
        return True

    # ── channel management ─────────────────────────────────────────────────────
    def set_monitored_channels(self, channel_ids: list[str]):
        self._monitored_channels = {c for c in channel_ids if c}
        logger.info(
            f"Monitoring {len(self._monitored_channels)} channels: "
            f"{list(self._monitored_channels)}"
        )
        # Schedule async join in the background (safe to call even if already joined)
        if self.client and TELETHON_AVAILABLE:
            asyncio.create_task(self._join_public_channels())

    async def _join_public_channels(self):
        """
        Join all username-based channels so Telethon receives their messages.
        Numeric-ID channels (private) cannot be joined this way.
        """
        for channel_id in list(self._monitored_channels):
            if channel_id.lstrip("-").isdigit():
                continue  # numeric ID — assume already a member or private
            username = _strip_tg_url(channel_id)  # strip https://t.me/ if present
            try:
                await self.client(JoinChannelRequest(username))
                logger.info(f"Joined channel: {username}")
            except UserAlreadyParticipantError:
                logger.info(f"Already a member of: {username}")
            except ChannelPrivateError:
                logger.warning(f"Cannot join private channel {username} — add the numeric ID instead")
            except Exception as e:
                logger.warning(f"Could not join {username}: {e}")

    def set_message_callback(self, callback: Callable):
        self.message_callback = callback

    async def get_dialogs(self) -> list[dict]:
        if not self.client or not TELETHON_AVAILABLE:
            return []
        dialogs = []
        async for dialog in self.client.iter_dialogs():
            if hasattr(dialog.entity, "broadcast") or hasattr(dialog.entity, "megagroup"):
                dialogs.append({
                    "id":       str(dialog.id),
                    "name":     dialog.name,
                    "username": getattr(dialog.entity, "username", None),
                    "type":     "channel" if getattr(dialog.entity, "broadcast", False) else "group",
                })
        return dialogs

    async def stop(self):
        self.running = False
        if self.client and TELETHON_AVAILABLE:
            await self.client.disconnect()


telegram_service = TelegramService()
