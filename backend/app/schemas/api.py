"""Pydantic schemas for request validation and API responses."""

from __future__ import annotations

from datetime import date
from pydantic import BaseModel, EmailStr, Field


class UserRegister(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=120)
    password: str = Field(min_length=6, max_length=128)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: dict


class ClaimCreate(BaseModel):
    answer_text: str = Field(default="", max_length=1000)


class ClaimDecision(BaseModel):
    decision: str = Field(pattern="^(accepted|rejected)$")


class ObjectResponse(BaseModel):
    id: int
    type: str
    status: str
    title: str
    description: str
    category_slug: str
    category_name: str
    zone_slug: str | None
    zone_name: str | None
    event_date: date
    image_url: str | None = None
    mask_url: str | None = None
    bbox: list[int] | None = None
    method: str | None = None
    palette: list[dict] = []
