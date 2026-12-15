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


class AuthService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def register(self, payload: RegisterRequest) -> UserResponse:
        existing = self.db.query(User).filter(User.email == payload.email).first()
        if existing:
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
        if not user or not verify_password(payload.password, user.hashed_password):
            raise HTTPException(status_code=401, detail="Invalid email or password")

        return self._create_session(user)

    def refresh(self, raw_token: str | None) -> AuthResponse:
        if not raw_token:
            raise HTTPException(status_code=400, detail="Refresh token is required")

        token = self._find_refresh_token(raw_token)
        if not token or token.revoked_at:
            raise HTTPException(status_code=401, detail="Invalid or revoked refresh token")

        expires_at = token.expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=UTC)
        if expires_at <= datetime.now(UTC):
            raise HTTPException(status_code=401, detail="Refresh token has expired")

        user = self.db.get(User, token.user_id)
        if not user:
            raise HTTPException(status_code=401, detail="User not found")

        token.revoked_at = datetime.now(UTC)
        return self._create_session(user)

    def logout(self, raw_token: str | None) -> None:
        if not raw_token:
            return

        token = self._find_refresh_token(raw_token)
        if token and not token.revoked_at:
            token.revoked_at = datetime.now(UTC)
            self.db.commit()

    def _find_refresh_token(self, raw_token: str) -> RefreshToken | None:
        return (
            self.db.query(RefreshToken)
            .filter(RefreshToken.token_hash == hash_token(raw_token))
            .first()
        )

    def _create_session(self, user: User) -> AuthResponse:
        refresh_token = generate_refresh_token()
        self.db.add(
            RefreshToken(
                user_id=user.id,
                token_hash=hash_token(refresh_token),
                expires_at=datetime.now(UTC) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
            )
        )
        self.db.commit()

        return AuthResponse(
            access_token=create_access_token(str(user.id), user.email),
            refresh_token=refresh_token,
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            user=UserResponse.model_validate(user),
        )
