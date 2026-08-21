from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.character import Character
from app.models.plot import Plot
from app.models.scene import Choice, Scene
from app.models.story import Story, StoryStatus
from app.models.world_state import WorldState
from app.schemas.seed import StorySeed
from app.services.settings_store import get_ai_settings


def _brief(setup: dict) -> str:
    parts = [
        f"Name: {setup.get('player_name') or ''}",
        "Genre: " + ", ".join(setup.get("genres") or []),
        "Tone: " + ", ".join(setup.get("tones") or []),
        f"Character: {setup.get('main_character') or ''}",
        f"Situation: {setup.get('starting_situation') or ''}",
    ]
    return "\n".join(parts)


async def create_story_from_setup(session: AsyncSession, setup: dict) -> Story:
    current = await get_ai_settings()
    story = Story(
        prompt=_brief(setup),
        player_name=(setup.get("player_name") or "").strip() or None,
        genres=list(setup.get("genres") or []),
        tones=list(setup.get("tones") or []),
        character_prompt=(setup.get("main_character") or "").strip() or None,
        situation=(setup.get("starting_situation") or "").strip() or None,
        provider=current.get("provider"),
        model=current.get("model"),
        voice_id="eve",
        status=StoryStatus.generating_seed,
    )
    session.add(story)
    await session.commit()
    await session.refresh(story)
    return story


def _character_traits(item, *, protagonist: bool, default_goal: str | None) -> dict:
    goals = []
    if item.goal:
        goals.append(item.goal)
    elif default_goal:
        goals.append(default_goal)
    traits: dict = {
        "mood": item.mood or ("focused" if protagonist else "unknown"),
        "goals": goals,
        "agency": item.agency or ("high" if protagonist else "medium"),
        "secrets_known": item.secrets if protagonist else [],
        "secrets": [] if protagonist else item.secrets,
    }
    if not protagonist:
        traits["relationship_score"] = (
            item.relationship_score if item.relationship_score is not None else 50
        )
    return traits


async def persist_seed(
    session: AsyncSession,
    story: Story,
    seed: StorySeed,
    last_ai_context: dict | None = None,
) -> Story:
    story.title = (seed.title or "Untitled")[:255]
    story.synopsis = seed.synopsis or None
    story.body = seed.first_scene.body
    story.status = StoryStatus.playing
    if last_ai_context is not None:
        story.last_ai_context = last_ai_context

    default_goal = seed.main_plot.current_stage or seed.main_plot.stakes or None
    protagonist = Character(
        story_id=story.id,
        name=seed.protagonist.name or story.player_name or "Protagonist",
        role="protagonist",
        is_protagonist=True,
        summary=seed.protagonist.summary or None,
        profile=seed.protagonist.profile or None,
        traits=_character_traits(seed.protagonist, protagonist=True, default_goal=default_goal),
        sort_order=0,
    )
    session.add(protagonist)
    for index, item in enumerate(seed.supporting_characters[:4], start=1):
        if not (item.name or item.summary or item.profile):
            continue
        session.add(
            Character(
                story_id=story.id,
                name=item.name or f"Character {index}",
                role=item.role or "supporting",
                is_protagonist=False,
                summary=item.summary or None,
                profile=item.profile or None,
                traits=_character_traits(item, protagonist=False, default_goal=item.summary),
                sort_order=index,
            )
        )

    main = seed.main_plot
    session.add(
        Plot(
            story_id=story.id,
            kind="main",
            title=main.title or "Main plot",
            summary=main.summary or None,
            current_stage=main.current_stage or None,
            stakes=main.stakes or None,
            status="active",
            sort_order=0,
        )
    )
    for index, item in enumerate(seed.subplots[:2], start=1):
        if not (item.title or item.summary):
            continue
        session.add(
            Plot(
                story_id=story.id,
                kind="subplot",
                title=item.title or f"Subplot {index}",
                summary=item.summary or None,
                current_stage=item.current_stage or None,
                stakes=item.stakes or None,
                status="active",
                sort_order=index,
            )
        )

    flags = seed.world_state.flags if isinstance(seed.world_state.flags, dict) else {}
    session.add(
        WorldState(
            story_id=story.id,
            location=seed.world_state.location or seed.first_scene.location or None,
            time_label=seed.world_state.time or None,
            atmosphere=seed.world_state.atmosphere or None,
            flags=flags,
        )
    )

    scene = Scene(
        story_id=story.id,
        sequence=1,
        title=seed.first_scene.title or None,
        body=seed.first_scene.body,
        location=seed.first_scene.location or seed.world_state.location or None,
        summary=seed.first_scene.summary or seed.first_scene.body[:280],
        goal=seed.first_scene.goal or seed.main_plot.current_stage or None,
        conflict=seed.first_scene.conflict or seed.main_plot.stakes or None,
        outcome=seed.first_scene.outcome or None,
        is_opening=True,
    )
    session.add(scene)
    await session.flush()
    for index, item in enumerate(seed.opening_choices[:4]):
        session.add(
            Choice(
                scene_id=scene.id,
                label=item.label.strip(),
                consequence=item.consequence or None,
                sort_order=index,
            )
        )
    story.current_scene_id = scene.id
    await session.commit()
    result = await session.execute(
        select(Story)
        .options(
            selectinload(Story.scenes).selectinload(Scene.choices),
            selectinload(Story.characters),
            selectinload(Story.plots),
            selectinload(Story.world_state),
        )
        .where(Story.id == story.id)
    )
    return result.scalar_one()
