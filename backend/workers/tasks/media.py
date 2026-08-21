from __future__ import annotations

import uuid

from app.core.config import settings
from app.core.database import SessionLocal
from app.models.story import Story, StoryStatus
from app.services import ai
from app.services.progress import publish_story
from workers.broker import broker


@broker.task
async def generate_media(story_id: str) -> None:
    async with SessionLocal() as session:
        story = await session.get(Story, uuid.UUID(story_id))
        if story is None:
            return
        story.status = StoryStatus.generating_media
        story.error = None
        await session.commit()
        await session.refresh(story)
        await publish_story(story)

        prompt = story.image_prompt or story.prompt
        dest = settings.image_dir / f"{story.id}.png"
        try:
            image_url = await ai.generate_illustration(prompt, dest)
            story.image_url = image_url
            story.status = StoryStatus.generating_voice
            await session.commit()
            await session.refresh(story)
            await publish_story(story)
        except Exception as exc:
            story.status = StoryStatus.failed
            story.error = str(exc)
            await session.commit()
            await session.refresh(story)
            await publish_story(story)
            return

    from workers.tasks.voice import generate_voice

    await generate_voice.kiq(story_id)
