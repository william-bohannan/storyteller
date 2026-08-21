from __future__ import annotations

import json
import uuid
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import settings
from app.models.scene import Scene
from app.models.story import Story, StoryStatus
from app.services.progress import get_redis

SESSION_KEY = "jarvis:story_session"

GENRES = (
    "Fantasy",
    "Sci-Fi",
    "Mystery",
    "Adventure",
    "Horror",
    "Romance",
    "Comedy",
    "Historical",
    "Fairytale",
    "Cyberpunk",
)

TONES = (
    "Whimsical",
    "Dark",
    "Hopeful",
    "Cozy",
    "Epic",
    "Humorous",
    "Tense",
    "Heartfelt",
    "Gritty",
    "Melancholy",
)


def empty_setup() -> dict[str, Any]:
    return {
        "started": False,
        "story_id": None,
        "player_name": "",
        "genres": [],
        "tones": [],
        "main_character": "",
        "starting_situation": "",
    }


def _normalize(data: dict[str, Any]) -> dict[str, Any]:
    setup = empty_setup()
    setup["started"] = bool(data.get("started"))
    story_id = data.get("story_id")
    setup["story_id"] = str(story_id) if story_id else None
    setup["player_name"] = str(data.get("player_name") or "")[:80]
    setup["main_character"] = str(data.get("main_character") or "")[:2000]
    setup["starting_situation"] = str(data.get("starting_situation") or "")[:2000]
    setup["genres"] = [
        item for item in list(data.get("genres") or []) if item in GENRES
    ]
    setup["tones"] = [item for item in list(data.get("tones") or []) if item in TONES]
    return setup


async def load_setup() -> dict[str, Any]:
    client = await get_redis()
    raw = await client.get(SESSION_KEY)
    if raw == "1":
        setup = empty_setup()
        setup["started"] = True
        return setup
    if not raw:
        return empty_setup()
    try:
        data = json.loads(raw)
    except (TypeError, ValueError, json.JSONDecodeError):
        return empty_setup()
    if not isinstance(data, dict):
        return empty_setup()
    return _normalize(data)


async def save_setup(setup: dict[str, Any]) -> dict[str, Any]:
    payload = _normalize(setup)
    client = await get_redis()
    await client.set(SESSION_KEY, json.dumps(payload))
    return payload


async def get_session_flag() -> bool:
    setup = await load_setup()
    return bool(setup["started"])


async def set_session_flag(active: bool, story_id: str | None = None) -> None:
    if active:
        setup = await load_setup()
        setup["started"] = True
        if story_id:
            setup["story_id"] = story_id
        await save_setup(setup)
        return
    client = await get_redis()
    await client.delete(SESSION_KEY)


async def story_started(session: AsyncSession) -> bool:
    if await get_session_flag():
        return True
    result = await session.execute(
        select(func.count())
        .select_from(Story)
        .where(
            Story.status.in_(
                (StoryStatus.generating_seed, StoryStatus.playing)
            )
        )
    )
    return int(result.scalar_one() or 0) > 0


def missing_setup_fields(setup: dict[str, Any]) -> list[str]:
    missing: list[str] = []
    if not str(setup.get("player_name") or "").strip():
        missing.append("YOUR NAME")
    if not setup.get("genres"):
        missing.append("GENRE")
    if not setup.get("tones"):
        missing.append("TONE")
    if not str(setup.get("main_character") or "").strip():
        missing.append("CHARACTER")
    if not str(setup.get("starting_situation") or "").strip():
        missing.append("SITUATION")
    return missing


async def session_state(session: AsyncSession) -> dict[str, Any]:
    setup = await load_setup()
    setup["started"] = await story_started(session)
    setup["genre_options"] = list(GENRES)
    setup["tone_options"] = list(TONES)
    setup["title"] = None
    setup["synopsis"] = None
    setup["scene"] = None
    setup["choices"] = []
    setup["error"] = None
    story_id = setup.get("story_id")
    if not story_id or not setup["started"]:
        return setup
    try:
        uid = uuid.UUID(str(story_id))
    except ValueError:
        return setup
    story = await session.get(
        Story,
        uid,
        options=[selectinload(Story.scenes).selectinload(Scene.choices)],
    )
    if story is None:
        return setup
    setup["title"] = story.title
    setup["synopsis"] = story.synopsis
    setup["error"] = story.error
    scene = None
    if story.current_scene_id:
        for item in story.scenes:
            if item.id == story.current_scene_id:
                scene = item
                break
    if scene is None and story.scenes:
        scene = min(story.scenes, key=lambda item: item.sequence)
    if scene is not None:
        setup["scene"] = {
            "id": scene.id,
            "title": scene.title,
            "body": scene.body,
            "location": scene.location,
        }
        setup["choices"] = [
            {
                "id": choice.id,
                "label": choice.label,
                "selected": choice.selected_at is not None,
            }
            for choice in sorted(scene.choices, key=lambda item: item.sort_order)
        ]
    return setup


def _clear_media() -> None:
    for directory in (settings.image_dir, settings.audio_dir):
        directory.mkdir(parents=True, exist_ok=True)
        for path in directory.iterdir():
            if path.is_file():
                path.unlink()


async def end_story_session(session: AsyncSession) -> None:
    result = await session.execute(select(Story))
    for story in result.scalars().all():
        await session.delete(story)
    await session.commit()
    try:
        _clear_media()
    finally:
        await set_session_flag(False)
