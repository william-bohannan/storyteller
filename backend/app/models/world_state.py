import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text, Uuid, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.story import Story


class WorldState(Base):
    __tablename__ = "world_states"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    story_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("stories.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    location: Mapped[str | None] = mapped_column(String(255))
    time_label: Mapped[str | None] = mapped_column(String(255))
    atmosphere: Mapped[str | None] = mapped_column(Text)
    flags: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    extras: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    story: Mapped[Story] = relationship(back_populates="world_state")
