import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.models.story import StoryStatus


class StoryCreate(BaseModel):
    prompt: str = Field(min_length=1, max_length=4000)
    voice_id: str = Field(default="eve", max_length=64)


class StorySessionUpdate(BaseModel):
    player_name: str | None = Field(default=None, max_length=80)
    genres: list[str] | None = None
    tones: list[str] | None = None
    main_character: str | None = Field(default=None, max_length=2000)
    starting_situation: str | None = Field(default=None, max_length=2000)


class StoryRead(BaseModel):
    id: uuid.UUID
    prompt: str
    title: str | None
    body: str | None
    image_url: str | None
    audio_url: str | None
    voice_id: str
    status: StoryStatus
    error: str | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class StoryEvent(BaseModel):
    story_id: uuid.UUID
    status: StoryStatus
    title: str | None = None
    body: str | None = None
    image_url: str | None = None
    audio_url: str | None = None
    error: str | None = None
