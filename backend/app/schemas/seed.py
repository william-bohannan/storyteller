from __future__ import annotations

import uuid
from typing import Any

from pydantic import BaseModel, Field, field_validator


class SeedPlot(BaseModel):
    title: str = ""
    summary: str = ""
    current_stage: str = ""
    stakes: str = ""

    @field_validator("title", "summary", "current_stage", "stakes", mode="before")
    @classmethod
    def coerce_str(cls, value: Any) -> str:
        return "" if value is None else str(value)


class SeedCharacter(BaseModel):
    name: str = ""
    role: str = "supporting"
    summary: str = ""
    profile: str = ""
    mood: str = ""
    goal: str = ""
    agency: str = ""
    relationship_score: int | None = None
    secrets: list[str] = Field(default_factory=list)

    @field_validator("name", "role", "summary", "profile", "mood", "goal", "agency", mode="before")
    @classmethod
    def coerce_str(cls, value: Any) -> str:
        return "" if value is None else str(value)

    @field_validator("secrets", mode="before")
    @classmethod
    def coerce_secrets(cls, value: Any) -> list[str]:
        if not isinstance(value, list):
            return []
        return [str(item) for item in value if item]

    @field_validator("relationship_score", mode="before")
    @classmethod
    def coerce_score(cls, value: Any) -> int | None:
        if value is None or value == "":
            return None
        try:
            return int(value)
        except (TypeError, ValueError):
            return None


class SeedWorld(BaseModel):
    location: str = ""
    time: str = ""
    atmosphere: str = ""
    flags: dict[str, Any] = Field(default_factory=dict)

    @field_validator("location", "time", "atmosphere", mode="before")
    @classmethod
    def coerce_str(cls, value: Any) -> str:
        return "" if value is None else str(value)

    @field_validator("flags", mode="before")
    @classmethod
    def coerce_flags(cls, value: Any) -> dict[str, Any]:
        return value if isinstance(value, dict) else {}


class SeedScene(BaseModel):
    title: str = ""
    body: str = ""
    location: str = ""
    summary: str = ""
    goal: str = ""
    conflict: str = ""
    outcome: str = ""

    @field_validator(
        "title", "body", "location", "summary", "goal", "conflict", "outcome", mode="before"
    )
    @classmethod
    def coerce_str(cls, value: Any) -> str:
        return "" if value is None else str(value)


class SeedChoice(BaseModel):
    label: str = ""
    consequence: str = ""

    @field_validator("label", "consequence", mode="before")
    @classmethod
    def coerce_str(cls, value: Any) -> str:
        return "" if value is None else str(value)


class StorySeed(BaseModel):
    title: str = ""
    synopsis: str = ""
    main_plot: SeedPlot = Field(default_factory=SeedPlot)
    subplots: list[SeedPlot] = Field(default_factory=list)
    protagonist: SeedCharacter = Field(default_factory=SeedCharacter)
    supporting_characters: list[SeedCharacter] = Field(default_factory=list)
    world_state: SeedWorld = Field(default_factory=SeedWorld)
    first_scene: SeedScene = Field(default_factory=SeedScene)
    opening_choices: list[SeedChoice] = Field(default_factory=list)

    @field_validator("title", "synopsis", mode="before")
    @classmethod
    def coerce_str(cls, value: Any) -> str:
        return "" if value is None else str(value)

    @field_validator("subplots", "supporting_characters", "opening_choices", mode="before")
    @classmethod
    def coerce_list(cls, value: Any) -> list:
        return value if isinstance(value, list) else []


class ChoiceRead(BaseModel):
    id: uuid.UUID
    label: str
    selected: bool = False


class SceneRead(BaseModel):
    id: uuid.UUID
    title: str | None = None
    body: str
    location: str | None = None


class StorySessionRead(BaseModel):
    started: bool
    story_id: str | None = None
    title: str | None = None
    synopsis: str | None = None
    player_name: str = ""
    genres: list[str] = Field(default_factory=list)
    tones: list[str] = Field(default_factory=list)
    main_character: str = ""
    starting_situation: str = ""
    genre_options: list[str] = Field(default_factory=list)
    tone_options: list[str] = Field(default_factory=list)
    scene: SceneRead | None = None
    choices: list[ChoiceRead] = Field(default_factory=list)
    error: str | None = None
