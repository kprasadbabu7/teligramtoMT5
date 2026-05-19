"""
Telegram client using Telethon — monitors channels and processes signals.
"""
import asyncio
import logging
from datetime import datetime
from typing import Optional, Callable
from config import settings
from signal_parser import parse_signal, is_update_message

logger = logging.getLogger(__name__)

try:
    from telethon import TelegramClient, events
    from telethon.tl.types import Channel as TGChannel
    TELETHON_AVAILABLE = True
except ImportError:
    TELETHON_AVAILABLE = False
    logger.warning("Telethon not installed")


class TelegramService:
    def __init__(self):
        self.client: Optional[object] = None
        self.running = False
        self.message_callback: Optional[Callable] = None
        self._monitored_channels: set[str] = set()

    async def start(self, phone: str = None) -> bool:
        if not TELETHON_AVAILABLE:
            logger.warning("Telethon not available — Telegram monitoring disabled")
            return False

        if not settings.TELEGRAM_API_ID or not settings.TELEGRAM_API_HASH or not settings.TELEGRAM_PHONE:
            logger.error("TELEGRAM_API_ID and TELEGRAM_API_HASH must be set in .env")
            return False

        self.client = TelegramClient(
            "session_copier",
            settings.TELEGRAM_API_ID,
            settings.TELEGRAM_API_HASH,
        )

        await self.client.start(phone=phone or settings.TELEGRAM_PHONE)
        me = await self.client.get_me()
        logger.info(f"Telegram connected as: {me.username or me.phone}")

        @self.client.on(events.NewMessage)
        async def handler(event):
            try:
                chat = await event.get_chat()
                chat_username = getattr(chat, "username", None) or str(chat.id)
                chat_id = str(chat.id)

                if chat_id not in self._monitored_channels and chat_username not in self._monitored_channels:
                    return

                raw_text = event.raw_text
                if not raw_text or len(raw_text) < 5:
                    return

                # Skip reply messages — these are thread replies, not new signals
                if event.message.reply_to is not None:
                    logger.debug(f"Skipped reply message from {chat_username}")
                    return

                # Skip "TP hit / SL hit / profit" update announcements
                if is_update_message(raw_text):
                    logger.debug(f"Skipped update message from {chat_username}: {raw_text[:60]}")
                    return

                parsed = parse_signal(raw_text)
                channel_info = {
                    "telegram_id": chat_id,
                    "username": chat_username,
                    "name": getattr(chat, "title", chat_username),
                }

                if self.message_callback:
                    await self.message_callback(raw_text, parsed, channel_info)

            except Exception as e:
                logger.error(f"Error handling message: {e}")

        self.running = True
        return True

    def set_monitored_channels(self, channel_ids: list[str]):
        self._monitored_channels = set(channel_ids)
        logger.info(f"Monitoring {len(self._monitored_channels)} Telegram channels")

    def set_message_callback(self, callback: Callable):
        self.message_callback = callback

    async def get_dialogs(self) -> list[dict]:
        if not self.client or not TELETHON_AVAILABLE:
            return []
        dialogs = []
        async for dialog in self.client.iter_dialogs():
            if hasattr(dialog.entity, "broadcast") or hasattr(dialog.entity, "megagroup"):
                dialogs.append({
                    "id": str(dialog.id),
                    "name": dialog.name,
                    "username": getattr(dialog.entity, "username", None),
                    "type": "channel" if getattr(dialog.entity, "broadcast", False) else "group",
                })
        return dialogs

    async def stop(self):
        self.running = False
        if self.client and TELETHON_AVAILABLE:
            await self.client.disconnect()


telegram_service = TelegramService()
