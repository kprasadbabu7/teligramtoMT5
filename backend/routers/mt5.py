from fastapi import APIRouter, HTTPException, Depends
from mt5_service import mt5_service
from auth import require_subscription
from models import User

router = APIRouter(prefix="/mt5", tags=["mt5"])


@router.get("/account")
async def get_account(_: User = Depends(require_subscription)):
    info = mt5_service.get_account_info()
    return {"connected": mt5_service.connected, **info}


@router.post("/connect")
async def connect_mt5(_: User = Depends(require_subscription)):
    success = mt5_service.connect()
    return {"success": success, "connected": mt5_service.connected}


@router.get("/positions")
async def get_positions(_: User = Depends(require_subscription)):
    from config import settings
    positions = mt5_service.get_open_positions(magic=settings.MAGIC_NUMBER)
    return {"positions": positions, "count": len(positions)}


@router.get("/pending-orders")
async def get_pending_orders(_: User = Depends(require_subscription)):
    orders = mt5_service.get_pending_orders()
    return {"orders": orders, "count": len(orders)}


@router.delete("/pending-orders/{ticket}")
async def cancel_pending_order(ticket: int, _: User = Depends(require_subscription)):
    result = mt5_service.cancel_pending_order(ticket)
    if not result["success"]:
        raise HTTPException(status_code=500, detail=result.get("error", "Cancel failed"))
    return {"success": True, "ticket": ticket}
