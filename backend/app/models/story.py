import enum
import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Enum, String, Text, Uuid, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.character import Character
    from app.models.plot import Plot
    from app.models.scene import Scene
    from app.models.world_state import WorldState


class StoryStatus(str, enum.Enum):
    pending = "pending"
    generating_seed = "generating_seed"
    generating_story = "generating_story"
    generating_media = "generating_media"
    generating_voice = "generating_voice"
    playing = "playing"
    complete = "complete"
    ended = "ended"
    failed = "failed"


class Story(Base):
    __tablename__ = "stories"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    prompt: Mapped[str] = mapped_column(Text, nullable=False)
    title: Mapped[str | None] = mapped_column(String(255))
    synopsis: Mapped[str | None] = mapped_column(Text)
    body: Mapped[str | None] = mapped_column(Text)
    image_prompt: Mapped[str | None] = mapped_column(Text)
    image_url: Mapped[str | None] = mapped_column(Text)
    audio_url: Mapped[str | None] = mapped_column(Text)
    voice_id: Mapped[str] = mapped_column(String(64), default="eve")
    player_name: Mapped[str | None] = mapped_column(String(80))
    genres: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    tones: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    character_prompt: Mapped[str | None] = mapped_column(Text)
    situation: Mapped[str | None] = mapped_column(Text)
    provider: Mapped[str | None] = mapped_column(String(32))
    model: Mapped[str | None] = mapped_column(String(128))
    current_scene_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True))
    last_ai_context: Mapped[dict | None] = mapped_column(JSONB)
    status: Mapped[StoryStatus] = mapped_column(
        Enum(StoryStatus, name="story_status", native_enum=False, length=32),
        default=StoryStatus.pending,
        nullable=False,
    )
    error: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    characters: Mapped[list["Character"]] = relationship(
        back_populates="story", cascade="all, delete-orphan"
    )
    plots: Mapped[list["Plot"]] = relationship(
        back_populates="story", cascade="all, delete-orphan"
    )
    world_state: Mapped["WorldState | None"] = relationship(
        back_populates="story", cascade="all, delete-orphan", uselist=False
    )
    scenes: Mapped[list["Scene"]] = relationship(
        back_populates="story", cascade="all, delete-orphan"
    )
