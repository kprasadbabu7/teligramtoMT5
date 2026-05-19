from fastapi import APIRouter, HTTPException, status, Depends
from pydantic import BaseModel, EmailStr
from models import User
from auth import hash_password, verify_password, create_access_token, get_current_user

router = APIRouter(prefix="/auth", tags=["auth"])


class RegisterIn(BaseModel):
    email: str
    password: str
    name: str


class LoginIn(BaseModel):
    email: str
    password: str


class UserOut(BaseModel):
    id: str
    email: str
    name: str
    is_admin: bool
    is_active: bool


@router.post("/register", response_model=UserOut, status_code=201)
async def register(body: RegisterIn):
    existing = await User.find_one(User.email == body.email.lower().strip())
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    user = User(
        email=body.email.lower().strip(),
        hashed_password=hash_password(body.password),
        name=body.name.strip(),
    )
    await user.insert()
    return UserOut(id=str(user.id), email=user.email, name=user.name,
                   is_admin=user.is_admin, is_active=user.is_active)


@router.post("/login")
async def login(body: LoginIn):
    user = await User.find_one(User.email == body.email.lower().strip())
    if not user or not verify_password(body.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account disabled")
    token = create_access_token({"sub": str(user.id)})
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": UserOut(id=str(user.id), email=user.email, name=user.name,
                        is_admin=user.is_admin, is_active=user.is_active),
    }


@router.get("/me", response_model=UserOut)
async def me(user: User = Depends(get_current_user)):
    return UserOut(id=str(user.id), email=user.email, name=user.name,
                   is_admin=user.is_admin, is_active=user.is_active)
