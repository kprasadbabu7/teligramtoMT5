from fastapi import APIRouter, Depends
from telegram_service import telegram_service
from auth import require_subscription
from models import User

router = APIRouter(prefix="/telegram", tags=["telegram"])


@router.get("/status")
async def telegram_status(_: User = Depends(require_subscription)):
    return {
        "connected": telegram_service.running,
        "monitored_channels": len(telegram_service._monitored_channels),
    }


@router.get("/dialogs")
async def list_dialogs(_: User = Depends(require_subscription)):
    dialogs = await telegram_service.get_dialogs()
    return {"dialogs": dialogs}
