from __future__ import annotations

import uuid

from app.core.config import settings
from app.core.database import SessionLocal
from app.models.story import Story, StoryStatus
from app.services import ai
from app.services.progress import publish_story
from workers.broker import broker


@broker.task
async def generate_voice(story_id: str) -> None:
    async with SessionLocal() as session:
        story = await session.get(Story, uuid.UUID(story_id))
        if story is None:
            return
        story.status = StoryStatus.generating_voice
        story.error = None
        await session.commit()
        await session.refresh(story)
        await publish_story(story)

        text = story.body or story.prompt
        dest = settings.audio_dir / f"{story.id}.mp3"
        try:
            audio_url = await ai.synthesize_speech(text, story.voice_id, dest)
            story.audio_url = audio_url
            story.status = StoryStatus.complete
        except Exception as exc:
            story.status = StoryStatus.failed
            story.error = str(exc)
        await session.commit()
        await session.refresh(story)
        await publish_story(story)
