"""Run this once to force-create/reset the admin user in MongoDB."""
import asyncio
from database import init_db
from models import User
from auth import hash_password
from config import settings


async def main():
    print(f"Connecting to MongoDB...")
    await init_db()
    print(f"Connected.")

    # Delete existing admin if any
    existing = await User.find_one(User.email == settings.ADMIN_EMAIL.lower())
    if existing:
        await existing.delete()
        print(f"Deleted old admin user.")

    admin = User(
        email=settings.ADMIN_EMAIL.lower(),
        hashed_password=hash_password(settings.ADMIN_PASSWORD),
        name="Admin",
        is_admin=True,
        is_active=True,
    )
    await admin.insert()
    print(f"\nAdmin user created:")
    print(f"  Email:    {settings.ADMIN_EMAIL}")
    print(f"  Password: {settings.ADMIN_PASSWORD}")
    print(f"  ID:       {admin.id}")


if __name__ == "__main__":
    asyncio.run(main())
