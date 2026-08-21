import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import require_user
from app.core.database import get_session
from app.models.story import Story, StoryStatus
from app.schemas.seed import StorySessionRead
from app.schemas.story import StoryCreate, StoryRead, StorySessionUpdate
from app.services import ai
from app.services.seed import create_story_from_setup, persist_seed
from app.services.story_session import (
    end_story_session,
    load_setup,
    missing_setup_fields,
    save_setup,
    session_state,
    set_session_flag,
    story_started,
)
from workers.tasks.story import generate_story

router = APIRouter(dependencies=[Depends(require_user)])


@router.get("/session", response_model=StorySessionRead)
async def read_session(
    session: AsyncSession = Depends(get_session),
) -> dict:
    return await session_state(session)


@router.put("/session", response_model=StorySessionRead)
async def update_session(
    payload: StorySessionUpdate,
    session: AsyncSession = Depends(get_session),
) -> dict:
    current = await load_setup()
    updates = payload.model_dump(exclude_unset=True)
    updates.pop("started", None)
    current.update(updates)
    await save_setup(current)
    return await session_state(session)


@router.post("/start", response_model=StorySessionRead)
async def start_story(session: AsyncSession = Depends(get_session)) -> dict:
    if await story_started(session):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A story is already started",
        )
    setup = await load_setup()
    missing = missing_setup_fields(setup)
    if missing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Fill in " + ", ".join(missing) + " before starting",
        )
    story = await create_story_from_setup(session, setup)
    try:
        seed, context = await ai.generate_story_seed(setup)
        await persist_seed(session, story, seed, last_ai_context=context)
    except Exception as exc:
        await session.rollback()
        leftover = await session.get(Story, story.id)
        if leftover is not None:
            await session.delete(leftover)
            await session.commit()
        if isinstance(exc, ai.AINotConfiguredError):
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=str(exc),
            ) from exc
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Could not generate the story seed: {exc}",
        ) from exc
    await set_session_flag(True, str(story.id))
    return await session_state(session)


@router.post("/end", response_model=StorySessionRead)
async def end_story(session: AsyncSession = Depends(get_session)) -> dict:
    if not await story_started(session):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="No story is started",
        )
    await end_story_session(session)
    return await session_state(session)


@router.post("", response_model=StoryRead, status_code=201)
async def create_story(
    payload: StoryCreate,
    session: AsyncSession = Depends(get_session),
) -> Story:
    if not await story_started(session):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Start a story from settings first",
        )
    story = Story(
        prompt=payload.prompt,
        voice_id=payload.voice_id,
        genres=[],
        tones=[],
        status=StoryStatus.pending,
    )
    session.add(story)
    await session.commit()
    await session.refresh(story)
    await generate_story.kiq(str(story.id))
    return story


@router.get("", response_model=list[StoryRead])
async def list_stories(
    session: AsyncSession = Depends(get_session),
) -> list[Story]:
    result = await session.execute(
        select(Story).order_by(Story.created_at.desc()).limit(50)
    )
    return list(result.scalars().all())


@router.get("/{story_id}", response_model=StoryRead)
async def get_story(
    story_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
) -> Story:
    story = await session.get(Story, story_id)
    if story is None:
        raise HTTPException(status_code=404, detail="Story not found")
    return story


@router.post("/{story_id}/choices/{choice_id}", response_model=StorySessionRead)
async def choose(
    story_id: uuid.UUID,
    choice_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
) -> dict:
    from datetime import datetime, timezone

    from sqlalchemy.orm import selectinload

    from app.models.scene import Choice, Scene

    setup = await load_setup()
    if str(setup.get("story_id") or "") != str(story_id):
        raise HTTPException(status_code=404, detail="Story not found")
    choice = await session.get(Choice, choice_id)
    if choice is None:
        raise HTTPException(status_code=404, detail="Choice not found")
    result = await session.execute(
        select(Scene)
        .options(selectinload(Scene.choices))
        .where(Scene.id == choice.scene_id, Scene.story_id == story_id)
    )
    scene_row = result.scalar_one_or_none()
    if scene_row is None:
        raise HTTPException(status_code=404, detail="Choice not found")
    now = datetime.now(timezone.utc)
    for item in scene_row.choices:
        item.selected_at = now if item.id == choice_id else None
    await session.commit()
    return await session_state(session)
