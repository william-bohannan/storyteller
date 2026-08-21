import json
import uuid
from typing import Any

import redis.asyncio as redis

from app.core.config import settings
from app.models.story import Story, StoryStatus

_client: redis.Redis | None = None

CHANNEL_PREFIX = "story:"


async def get_redis() -> redis.Redis:
    global _client
    if _client is None:
        _client = redis.from_url(settings.redis_url, decode_responses=True)
    return _client


def story_channel(story_id: uuid.UUID | str) -> str:
    return f"{CHANNEL_PREFIX}{story_id}"


def story_payload(story: Story) -> dict[str, Any]:
    return {
        "story_id": str(story.id),
        "status": story.status.value if isinstance(story.status, StoryStatus) else story.status,
        "title": story.title,
        "body": story.body,
        "image_url": story.image_url,
        "audio_url": story.audio_url,
        "error": story.error,
    }


async def publish_story(story: Story) -> None:
    client = await get_redis()
    await client.publish(story_channel(story.id), json.dumps(story_payload(story)))


async def ping_redis() -> bool:
    client = await get_redis()
    return bool(await client.ping())
