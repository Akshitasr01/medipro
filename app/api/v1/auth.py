from fastapi import APIRouter, Depends, HTTPException, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.db.repositories import user_repo
from app.dependencies import get_database
from app.middleware.auth import get_current_user
from app.models.auth import TokenResponse, UserLogin, UserRegister
from app.services.auth import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)

router = APIRouter()


@router.post("/register", response_model=TokenResponse, status_code=201)
async def register(
    body: UserRegister,
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    """Register a new user account."""
    existing = await user_repo.get_user_by_email(db, body.email)
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")

    user = await user_repo.create_user(
        db,
        email=body.email,
        hashed_password=hash_password(body.password),
        name=body.name,
        role=body.role,
        patient_id=body.patient_id,
    )

    user_id = str(user["_id"])
    return TokenResponse(
        access_token=create_access_token(user_id, body.role),
        refresh_token=create_refresh_token(user_id),
    )


@router.post("/login", response_model=TokenResponse)
async def login(
    body: UserLogin,
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    """Authenticate and get access + refresh tokens."""
    user = await user_repo.get_user_by_email(db, body.email)
    if not user or not verify_password(body.password, user["hashed_password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    if not user.get("is_active", True):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account disabled")

    user_id = str(user["_id"])
    return TokenResponse(
        access_token=create_access_token(user_id, user.get("role", "patient")),
        refresh_token=create_refresh_token(user_id),
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(
    refresh_token: str,
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    """Get a new access token using a refresh token."""
    payload = decode_token(refresh_token)
    if payload is None or payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )

    user_id = payload.get("sub")
    user = await user_repo.get_user_by_id(db, user_id)
    if not user or not user.get("is_active", True):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")

    return TokenResponse(
        access_token=create_access_token(user_id, user.get("role", "patient")),
        refresh_token=create_refresh_token(user_id),
    )


@router.get("/me")
async def get_me(user: dict = Depends(get_current_user)):
    """Get the current authenticated user's profile."""
    return {
        "id": str(user["_id"]),
        "email": user["email"],
        "name": user["name"],
        "role": user.get("role", "patient"),
        "patient_id": user.get("patient_id"),
    }
