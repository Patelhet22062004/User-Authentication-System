from datetime import UTC, datetime, timedelta

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import (
    create_access_token,
    generate_refresh_token,
    hash_password,
    hash_token,
    verify_password,
)
from app.models.refresh_token import RefreshToken
from app.models.user import User
from app.schemas.auth import AuthResponse, LoginRequest, RegisterRequest, UserResponse


def _to_utc(dt: datetime) -> datetime:
    return dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt.astimezone(UTC)


class AuthService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def register(self, payload: RegisterRequest) -> UserResponse:
        existing = self.db.query(User).filter(User.email == payload.email).first()
        if existing is not None:
            raise HTTPException(status_code=409, detail="An account with this email already exists")

        user = User(
            name=payload.name,
            email=payload.email,
            hashed_password=hash_password(payload.password),
        )
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return UserResponse.model_validate(user)

    def login(self, payload: LoginRequest) -> AuthResponse:
        user = self.db.query(User).filter(User.email == payload.email).first()
        if user is None or not verify_password(payload.password, user.hashed_password):
            raise HTTPException(status_code=401, detail="Invalid email or password")

        access_token = create_access_token(str(user.id), user.email)
        raw_refresh_token = generate_refresh_token()

        self.db.add(
            RefreshToken(
                user_id=user.id,
                token_hash=hash_token(raw_refresh_token),
                expires_at=datetime.now(UTC) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
            )
        )
        self.db.commit()

        return AuthResponse(
            access_token=access_token,
            refresh_token=raw_refresh_token,
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            user=UserResponse.model_validate(user),
        )

    def refresh(self, raw_refresh_token: str | None) -> AuthResponse:
        if not raw_refresh_token:
            raise HTTPException(status_code=400, detail="Refresh token is required")

        stored = (
            self.db.query(RefreshToken)
            .filter(RefreshToken.token_hash == hash_token(raw_refresh_token))
            .first()
        )
        if stored is None or stored.revoked_at is not None:
            raise HTTPException(status_code=401, detail="Invalid or revoked refresh token")

        if _to_utc(stored.expires_at) <= datetime.now(UTC):
            raise HTTPException(status_code=401, detail="Refresh token has expired")

        user = self.db.query(User).filter(User.id == stored.user_id).first()
        if user is None:
            raise HTTPException(status_code=401, detail="User not found")

        # Rotation: the presented refresh token is single-use. Revoke it and issue a new one,
        # so a stolen-and-replayed old token is rejected.
        stored.revoked_at = datetime.now(UTC)
        new_raw_refresh_token = generate_refresh_token()
        self.db.add(
            RefreshToken(
                user_id=user.id,
                token_hash=hash_token(new_raw_refresh_token),
                expires_at=datetime.now(UTC) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
            )
        )
        self.db.commit()

        access_token = create_access_token(str(user.id), user.email)
        return AuthResponse(
            access_token=access_token,
            refresh_token=new_raw_refresh_token,
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            user=UserResponse.model_validate(user),
        )

    def logout(self, raw_refresh_token: str | None) -> None:
        if not raw_refresh_token:
            return
        stored = (
            self.db.query(RefreshToken)
            .filter(RefreshToken.token_hash == hash_token(raw_refresh_token))
            .first()
        )
        if stored is not None and stored.revoked_at is None:
            stored.revoked_at = datetime.now(UTC)
            self.db.commit()
