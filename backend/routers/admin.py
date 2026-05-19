from datetime import datetime, timedelta
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional
from models import User, Package, Subscription
from auth import require_admin, hash_password

router = APIRouter(prefix="/admin", tags=["admin"])


# ── Packages ───────────────────────────────────────────────────────────────────

class PackageIn(BaseModel):
    name: str
    description: str = ""
    days: int
    price: float = 0.0
    is_active: bool = True


class PackageOut(BaseModel):
    id: str
    name: str
    description: str
    days: int
    price: float
    is_active: bool


@router.get("/packages", response_model=list[PackageOut])
async def list_packages(_=Depends(require_admin)):
    packages = await Package.find_all().to_list()
    return [PackageOut(id=str(p.id), name=p.name, description=p.description,
                       days=p.days, price=p.price, is_active=p.is_active) for p in packages]


@router.post("/packages", response_model=PackageOut, status_code=201)
async def create_package(body: PackageIn, _=Depends(require_admin)):
    pkg = Package(**body.model_dump())
    await pkg.insert()
    return PackageOut(id=str(pkg.id), name=pkg.name, description=pkg.description,
                      days=pkg.days, price=pkg.price, is_active=pkg.is_active)


@router.patch("/packages/{pkg_id}", response_model=PackageOut)
async def update_package(pkg_id: str, body: PackageIn, _=Depends(require_admin)):
    pkg = await Package.get(pkg_id)
    if not pkg:
        raise HTTPException(status_code=404, detail="Package not found")
    for k, v in body.model_dump().items():
        setattr(pkg, k, v)
    await pkg.save()
    return PackageOut(id=str(pkg.id), name=pkg.name, description=pkg.description,
                      days=pkg.days, price=pkg.price, is_active=pkg.is_active)


@router.delete("/packages/{pkg_id}")
async def delete_package(pkg_id: str, _=Depends(require_admin)):
    pkg = await Package.get(pkg_id)
    if not pkg:
        raise HTTPException(status_code=404, detail="Package not found")
    await pkg.delete()
    return {"ok": True}


# ── Users ──────────────────────────────────────────────────────────────────────

class UserAdminOut(BaseModel):
    id: str
    email: str
    name: str
    is_admin: bool
    is_active: bool
    created_at: str
    subscription_status: Optional[str] = None
    subscription_end: Optional[str] = None


@router.get("/users", response_model=list[UserAdminOut])
async def list_users(_=Depends(require_admin)):
    users = await User.find_all().to_list()
    now = datetime.utcnow()
    result = []
    for u in users:
        sub = await Subscription.find_one(
            Subscription.user_id == u.id,
            Subscription.status == "active",
        )
        result.append(UserAdminOut(
            id=str(u.id), email=u.email, name=u.name,
            is_admin=u.is_admin, is_active=u.is_active,
            created_at=u.created_at.isoformat() if u.created_at else "",
            subscription_status=sub.status if sub else None,
            subscription_end=sub.end_date.isoformat() if sub else None,
        ))
    return result


@router.patch("/users/{user_id}/toggle")
async def toggle_user(user_id: str, _=Depends(require_admin)):
    user = await User.get(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.is_active = not user.is_active
    await user.save()
    return {"is_active": user.is_active}


# ── Subscriptions ──────────────────────────────────────────────────────────────

class SubscriptionIn(BaseModel):
    user_id: str
    package_id: str


class SubscriptionOut(BaseModel):
    id: str
    user_id: str
    package_id: str
    package_name: str
    start_date: str
    end_date: str
    status: str


@router.get("/subscriptions", response_model=list[SubscriptionOut])
async def list_subscriptions(_=Depends(require_admin)):
    subs = await Subscription.find_all().to_list()
    return [SubscriptionOut(
        id=str(s.id), user_id=str(s.user_id), package_id=str(s.package_id),
        package_name=s.package_name, start_date=s.start_date.isoformat(),
        end_date=s.end_date.isoformat(), status=s.status,
    ) for s in subs]


@router.post("/subscriptions", response_model=SubscriptionOut, status_code=201)
async def assign_subscription(body: SubscriptionIn, admin=Depends(require_admin)):
    user = await User.get(body.user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    pkg = await Package.get(body.package_id)
    if not pkg:
        raise HTTPException(status_code=404, detail="Package not found")

    # Expire any existing active sub for this user
    existing_subs = await Subscription.find(
        Subscription.user_id == user.id,
        Subscription.status == "active",
    ).to_list()
    for s in existing_subs:
        s.status = "cancelled"
        await s.save()

    now = datetime.utcnow()
    sub = Subscription(
        user_id=user.id,
        package_id=pkg.id,
        package_name=pkg.name,
        start_date=now,
        end_date=now + timedelta(days=pkg.days),
        status="active",
        activated_by=admin.id,
    )
    await sub.insert()
    return SubscriptionOut(
        id=str(sub.id), user_id=str(sub.user_id), package_id=str(sub.package_id),
        package_name=sub.package_name, start_date=sub.start_date.isoformat(),
        end_date=sub.end_date.isoformat(), status=sub.status,
    )


@router.delete("/subscriptions/{sub_id}")
async def revoke_subscription(sub_id: str, _=Depends(require_admin)):
    sub = await Subscription.get(sub_id)
    if not sub:
        raise HTTPException(status_code=404, detail="Subscription not found")
    sub.status = "cancelled"
    await sub.save()
    return {"ok": True}
