from __future__ import annotations

import sqlite3
from datetime import timedelta, UTC, datetime
from uuid import uuid4

from fastapi import HTTPException, status

from app.auth.repository import AuthRepository
from app.auth.schemas import AuthTokens, LoginResponse, RegisterRequest, UserRead, UserRole
from app.auth.security import (
    create_refresh_token,
    create_token,
    decode_token,
    hash_password,
    hash_refresh_token,
    verify_password,
)
from app.core.config import Settings


class AuthService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.repository = AuthRepository(settings.auth_database_path)

    def register_user(self, request: RegisterRequest, role: UserRole = UserRole.USER) -> UserRead:
        if self.repository.get_user_by_username(request.username):
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="用户名已存在")
        if self.repository.get_user_by_email(str(request.email)):
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="邮箱已存在")

        try:
            user = self.repository.create_user(
                user_id=str(uuid4()),
                username=request.username,
                email=str(request.email),
                password_hash=hash_password(request.password),
                role=role.value,
                display_name=request.username,
            )
        except sqlite3.IntegrityError as exc:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="用户已存在") from exc
        return self._to_user_read(user)

    def login(self, username_or_email: str, password: str) -> LoginResponse:
        user = self.repository.get_user_by_username_or_email(username_or_email)
        if not user or not verify_password(password, user["password_hash"]):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="用户名或密码错误")
        tokens = self._issue_tokens(user["id"], user["role"])
        return LoginResponse(user=self._to_user_read(user), **tokens.model_dump())

    def get_user_from_access_token(self, token: str) -> UserRead:
        payload = self._decode_access_token(token)
        user = self.repository.get_user_by_id(str(payload["sub"]))
        if not user:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="用户不存在")
        return self._to_user_read(user)

    def refresh(self, refresh_token: str) -> AuthTokens:
        token_hash = hash_refresh_token(refresh_token)
        stored_token = self.repository.get_active_refresh_token(token_hash)
        if not stored_token:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="刷新令牌无效")
        user = self.repository.get_user_by_id(stored_token["user_id"])
        if not user:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="用户不存在")
        self.repository.revoke_refresh_token(token_hash)
        return self._issue_tokens(user["id"], user["role"])

    def logout(self, refresh_token: str | None = None) -> None:
        if refresh_token:
            self.repository.revoke_refresh_token(hash_refresh_token(refresh_token))

    def bootstrap_admin(self) -> None:
        username = self.settings.bootstrap_admin_username.strip()
        email = self.settings.bootstrap_admin_email.strip()
        password = self.settings.bootstrap_admin_password
        if not username or not email or not password:
            return
        if self.repository.get_user_by_username(username) or self.repository.get_user_by_email(email):
            return
        request = RegisterRequest(
            username=username,
            email=email,
            password=password,
            confirm_password=password,
        )
        self.register_user(request, role=UserRole.ADMIN)

    def _issue_tokens(self, user_id: str, role: str) -> AuthTokens:
        access_token = create_token(
            {"sub": user_id, "role": role, "type": "access"},
            self.settings.jwt_secret,
            timedelta(minutes=self.settings.access_token_expire_minutes),
        )
        refresh_token = create_refresh_token()
        refresh_expires_at = datetime.now(UTC) + timedelta(days=self.settings.refresh_token_expire_days)
        self.repository.save_refresh_token(
            token_id=str(uuid4()),
            token_hash=hash_refresh_token(refresh_token),
            user_id=user_id,
            expires_at=refresh_expires_at,
        )
        return AuthTokens(accessToken=access_token, refreshToken=refresh_token)

    def _decode_access_token(self, token: str) -> dict:
        try:
            payload = decode_token(token, self.settings.jwt_secret)
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="认证令牌无效") from exc
        if payload.get("type") != "access":
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="认证令牌类型错误")
        return payload

    def _to_user_read(self, user: dict) -> UserRead:
        return UserRead(
            id=user["id"],
            username=user["username"],
            email=user["email"],
            role=UserRole(user["role"]),
            displayName=user.get("display_name"),
        )


def create_auth_service(settings: Settings) -> AuthService:
    return AuthService(settings)
