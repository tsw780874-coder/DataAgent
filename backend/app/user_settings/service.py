from __future__ import annotations

from fastapi import HTTPException, status

from app.auth.repository import AuthRepository
from app.auth.schemas import UserRead, UserRole
from app.auth.security import hash_password, verify_password
from app.user_settings.schemas import (
    ChangePasswordRequest,
    ModelDefaultRequest,
    UserPreferences,
    UserProfileUpdate,
)
from app.user_settings.store import SQLiteUserPreferencesStore


class UserSettingsService:
    def __init__(self, *, auth_repository: AuthRepository, preferences_store: SQLiteUserPreferencesStore) -> None:
        self.auth_repository = auth_repository
        self.preferences_store = preferences_store

    def get_preferences(self, user_id: str) -> UserPreferences:
        return self.preferences_store.get(user_id)

    def save_preferences(self, user_id: str, preferences: UserPreferences) -> UserPreferences:
        return self.preferences_store.save(user_id, preferences)

    def get_default_model(self, user_id: str) -> ModelDefaultRequest:
        return ModelDefaultRequest(default_model=self.get_preferences(user_id).default_model)

    def save_default_model(self, user_id: str, request: ModelDefaultRequest) -> ModelDefaultRequest:
        current = self.get_preferences(user_id)
        saved = self.preferences_store.save(
            user_id,
            UserPreferences(
                language=current.language,
                theme=current.theme,
                default_model=request.default_model,
            ),
        )
        return ModelDefaultRequest(default_model=saved.default_model)

    def update_profile(self, user_id: str, request: UserProfileUpdate) -> UserRead:
        existing_by_email = self.auth_repository.get_user_by_email(request.email)
        if existing_by_email and existing_by_email["id"] != user_id:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="邮箱已存在")

        user = self.auth_repository.update_user_profile(
            user_id=user_id,
            email=request.email,
            display_name=request.displayName.strip(),
        )
        if not user:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="用户不存在")
        return _to_user_read(user)

    def change_password(self, user_id: str, request: ChangePasswordRequest) -> None:
        user = self.auth_repository.get_user_by_id(user_id)
        if not user:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="用户不存在")
        if not verify_password(request.current_password, user["password_hash"]):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="当前密码不正确")
        self.auth_repository.update_password_hash(user_id=user_id, password_hash=hash_password(request.new_password))


def _to_user_read(user: dict) -> UserRead:
    return UserRead(
        id=user["id"],
        username=user["username"],
        email=user["email"],
        role=UserRole(user["role"]),
        displayName=user.get("display_name"),
    )
