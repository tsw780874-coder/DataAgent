from enum import StrEnum
import re

from pydantic import BaseModel, Field, field_validator, model_validator


class UserRole(StrEnum):
    USER = "USER"
    ADMIN = "ADMIN"


class UserRead(BaseModel):
    id: str
    username: str
    email: str
    role: UserRole
    displayName: str | None = None


class RegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=64)
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=8, max_length=256)
    confirm_password: str = Field(min_length=8, max_length=256)

    @field_validator("email")
    @classmethod
    def email_must_be_valid(cls, value: str) -> str:
        normalized = value.strip().lower()
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", normalized):
            raise ValueError("邮箱格式不正确")
        return normalized

    @model_validator(mode="after")
    def passwords_must_match(self) -> "RegisterRequest":
        if self.password != self.confirm_password:
            raise ValueError("两次输入的密码不一致")
        return self


class LoginRequest(BaseModel):
    usernameOrEmail: str = Field(min_length=1, max_length=255)
    password: str = Field(min_length=1, max_length=256)


class RefreshRequest(BaseModel):
    refreshToken: str = Field(min_length=1)


class AuthTokens(BaseModel):
    accessToken: str
    refreshToken: str


class LoginResponse(AuthTokens):
    user: UserRead
