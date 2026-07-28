from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

LanguageCode = Literal["zh-CN", "en-US"]
ThemeCode = Literal["light", "dark"]
ModelId = Literal["deepseek-v4-pro", "deepseek-v4-flash", "qwen3.6-flash", "glm-4.7-flash", "groq"]


class UserPreferences(BaseModel):
    language: LanguageCode = "zh-CN"
    theme: ThemeCode = "light"
    default_model: ModelId | None = None


class ModelDefaultRequest(BaseModel):
    default_model: ModelId | None = None


class UserProfileUpdate(BaseModel):
    displayName: str = Field(min_length=1, max_length=80)
    email: str = Field(min_length=3, max_length=255)

    @field_validator("email")
    @classmethod
    def email_must_be_valid(cls, value: str) -> str:
        normalized = value.strip().lower()
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", normalized):
            raise ValueError("邮箱格式不正确")
        return normalized


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=1, max_length=256)
    new_password: str = Field(min_length=8, max_length=256)
    confirm_password: str = Field(min_length=8, max_length=256)

    @model_validator(mode="after")
    def passwords_must_match(self) -> "ChangePasswordRequest":
        if self.new_password != self.confirm_password:
            raise ValueError("两次输入的新密码不一致")
        return self
