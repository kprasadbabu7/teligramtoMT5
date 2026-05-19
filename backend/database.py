from motor.motor_asyncio import AsyncIOMotorClient
from beanie import init_beanie
from config import settings

_client: AsyncIOMotorClient = None


def get_client() -> AsyncIOMotorClient:
    global _client
    if _client is None:
        _client = AsyncIOMotorClient(settings.MONGODB_URL)
    return _client


async def init_db():
    client = get_client()
    from models import User, Package, Subscription, Channel, Signal, Trade, AppSettings
    await init_beanie(
        database=client[settings.MONGODB_DB_NAME],
        document_models=[User, Package, Subscription, Channel, Signal, Trade, AppSettings],
    )
