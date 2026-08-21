from __future__ import annotations

import uuid

from app.core.database import SessionLocal
from app.models.story import Story, StoryStatus
from app.services import ai
from app.services.progress import publish_story
from workers.broker import broker


async def _load(story_id: str) -> Story | None:
    async with SessionLocal() as session:
        return await session.get(Story, uuid.UUID(story_id))


async def _save(story: Story) -> None:
    async with SessionLocal() as session:
        attached = await session.merge(story)
        await session.commit()
        await session.refresh(attached)
        story.status = attached.status
        story.title = attached.title
        story.body = attached.body
        story.image_prompt = attached.image_prompt
        story.image_url = attached.image_url
        story.audio_url = attached.audio_url
        story.error = attached.error
        story.updated_at = attached.updated_at
    await publish_story(story)


@broker.task
async def generate_story(story_id: str) -> None:
    story = await _load(story_id)
    if story is None:
        return

    story.status = StoryStatus.generating_story
    story.error = None
    await _save(story)

    try:
        copy = await ai.generate_story_copy(story.prompt)
        story.title = copy["title"]
        story.body = copy["body"]
        story.image_prompt = copy["image_prompt"]
        story.status = StoryStatus.generating_media
        await _save(story)
    except Exception as exc:
        story.status = StoryStatus.failed
        story.error = str(exc)
        await _save(story)
        return

    from workers.tasks.media import generate_media

    await generate_media.kiq(story_id)
