from __future__ import annotations

from fastapi import APIRouter, Depends, Header, HTTPException, Response, status

from app.auth.schemas import AuthTokens, LoginRequest, LoginResponse, RefreshRequest, RegisterRequest, UserRead
from app.auth.service import AuthService, create_auth_service
from app.core.config import Settings, get_settings

router = APIRouter(prefix="/auth", tags=["auth"])


def get_auth_service(settings: Settings = Depends(get_settings)) -> AuthService:
    return create_auth_service(settings)


def get_bearer_token(authorization: str | None = Header(default=None)) -> str:
    if not authorization:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="缺少认证令牌")
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="认证头格式错误")
    return token


def get_current_user(
    token: str = Depends(get_bearer_token),
    auth_service: AuthService = Depends(get_auth_service),
) -> UserRead:
    return auth_service.get_user_from_access_token(token)


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def register(request: RegisterRequest, auth_service: AuthService = Depends(get_auth_service)) -> UserRead:
    return auth_service.register_user(request)


@router.post("/login", response_model=LoginResponse)
def login(request: LoginRequest, auth_service: AuthService = Depends(get_auth_service)) -> LoginResponse:
    return auth_service.login(request.usernameOrEmail, request.password)


@router.get("/me", response_model=UserRead)
def me(current_user: UserRead = Depends(get_current_user)) -> UserRead:
    return current_user


@router.post("/refresh", response_model=AuthTokens)
def refresh(request: RefreshRequest, auth_service: AuthService = Depends(get_auth_service)) -> AuthTokens:
    return auth_service.refresh(request.refreshToken)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    request: RefreshRequest | None = None,
    auth_service: AuthService = Depends(get_auth_service),
    _: UserRead = Depends(get_current_user),
) -> Response:
    auth_service.logout(request.refreshToken if request else None)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
