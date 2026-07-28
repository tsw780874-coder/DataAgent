from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_v1_router
from app.auth.service import create_auth_service
from app.core.config import get_settings
from app.core.logging import configure_logging


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(settings.log_level)

    if settings.environment != "test" and settings.jwt_secret == "change-this-local-development-secret":
        raise RuntimeError(
            "JWT secret is still the default value. "
            "Set DATAAGENT_JWT_SECRET in your .env file to a long random string. "
            "Generate one with: python -c \"import secrets; print(secrets.token_urlsafe(64))\""
        )

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        debug=settings.debug,
    )
    cors_origins = [origin.strip() for origin in settings.cors_origins.split(",") if origin.strip()]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    create_auth_service(settings).bootstrap_admin()
    app.include_router(api_v1_router, prefix=settings.api_v1_prefix)
    return app


app = create_app()
