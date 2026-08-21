from typing import Literal

from pydantic import BaseModel, Field


class ModelRead(BaseModel):
    id: str
    name: str


class ProviderRead(BaseModel):
    id: str
    name: str
    configured: bool
    models: list[ModelRead]


class SettingsUpdate(BaseModel):
    provider: Literal["zen", "xai"]
    model: str = Field(min_length=1, max_length=128)


class SettingsRead(BaseModel):
    provider: str
    model: str
    story_started: bool
    providers: list[ProviderRead]
