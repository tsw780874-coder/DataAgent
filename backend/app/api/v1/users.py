from __future__ import annotations

from fastapi import APIRouter, Depends, Response, status

from app.api.v1.auth import get_current_user
from app.auth.repository import AuthRepository
from app.auth.schemas import UserRead
from app.core.config import Settings, get_settings
from app.user_settings import (
    ChangePasswordRequest,
    SQLiteUserPreferencesStore,
    UserPreferences,
    UserProfileUpdate,
    UserSettingsService,
)

router = APIRouter(prefix="/users", tags=["users"])


def get_user_settings_service(settings: Settings = Depends(get_settings)) -> UserSettingsService:
    return UserSettingsService(
        auth_repository=AuthRepository(settings.auth_database_path),
        preferences_store=SQLiteUserPreferencesStore(settings.app_state_database_path),
    )


@router.get("/me/preferences", response_model=UserPreferences)
def get_my_preferences(
    current_user: UserRead = Depends(get_current_user),
    service: UserSettingsService = Depends(get_user_settings_service),
) -> UserPreferences:
    return service.get_preferences(current_user.id)


@router.put("/me/preferences", response_model=UserPreferences)
def save_my_preferences(
    request: UserPreferences,
    current_user: UserRead = Depends(get_current_user),
    service: UserSettingsService = Depends(get_user_settings_service),
) -> UserPreferences:
    return service.save_preferences(current_user.id, request)


@router.patch("/me/profile", response_model=UserRead)
def update_my_profile(
    request: UserProfileUpdate,
    current_user: UserRead = Depends(get_current_user),
    service: UserSettingsService = Depends(get_user_settings_service),
) -> UserRead:
    return service.update_profile(current_user.id, request)


@router.post("/me/change-password", status_code=status.HTTP_204_NO_CONTENT)
def change_my_password(
    request: ChangePasswordRequest,
    current_user: UserRead = Depends(get_current_user),
    service: UserSettingsService = Depends(get_user_settings_service),
) -> Response:
    service.change_password(current_user.id, request)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
