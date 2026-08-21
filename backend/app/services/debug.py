from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.scene import Scene
from app.models.story import Story
from app.services.ai import context_record, estimate_tokens
from app.services.story_session import load_setup


def _clip(text: str | None, limit: int = 280) -> str:
    value = (text or "").strip()
    if len(value) <= limit:
        return value
    return value[: limit - 1].rstrip() + "…"


def _traits(character) -> dict[str, Any]:
    raw = character.traits if isinstance(character.traits, dict) else {}
    goals = raw.get("goals") or []
    if isinstance(goals, str):
        goals = [goals]
    secrets = raw.get("secrets") or raw.get("secrets_known") or []
    if isinstance(secrets, str):
        secrets = [secrets]
    score = raw.get("relationship_score")
    try:
        score = int(score) if score is not None else None
    except (TypeError, ValueError):
        score = None
    return {
        "mood": raw.get("mood") or "unknown",
        "goals": [str(item) for item in goals if item],
        "agency": raw.get("agency") or "unknown",
        "relationship_score": score,
        "secrets": [str(item) for item in secrets if item],
        "secrets_known": [str(item) for item in (raw.get("secrets_known") or []) if item]
        if isinstance(raw.get("secrets_known"), list)
        else [],
    }


def _scene_summary(scene: Scene) -> str:
    return scene.summary or _clip(scene.body)


def build_next_context(story: Story) -> dict[str, Any]:
    plots = sorted(story.plots, key=lambda item: item.sort_order)
    main = next((item for item in plots if item.kind == "main"), None)
    subplots = [item for item in plots if item.kind != "main"]
    world = story.world_state
    scenes = sorted(story.scenes, key=lambda item: item.sequence)
    current = None
    if story.current_scene_id:
        current = next((item for item in scenes if item.id == story.current_scene_id), None)
    if current is None and scenes:
        current = scenes[-1]
    selected = None
    if current is not None:
        selected = next(
            (item for item in current.choices if item.selected_at is not None),
            None,
        )

    sheets = []
    for character in sorted(story.characters, key=lambda item: item.sort_order):
        traits = _traits(character)
        sheets.append(
            "\n".join(
                [
                    f"{character.name} ({character.role})",
                    character.profile or character.summary or "",
                    f"Mood: {traits['mood']}",
                    "Goals: " + (", ".join(traits["goals"]) or "—"),
                    f"Agency: {traits['agency']}",
                ]
            ).strip()
        )

    constraints = [
        f"Status: {story.status.value if hasattr(story.status, 'value') else story.status}",
        "Genre: " + ", ".join(story.genres or []),
        "Tone: " + ", ".join(story.tones or []),
        "Keep the protagonist name " + (story.player_name or "unchanged"),
        "Continue from the current scene and the player's last choice",
        "Do not resolve the main plot in this beat",
    ]

    sections = [
        {
            "name": "Story bible",
            "text": "\n".join(
                [
                    f"Title: {story.title or 'Untitled'}",
                    f"Synopsis: {story.synopsis or ''}",
                    f"Main plot: {main.title if main else '—'}",
                    f"Stage: {main.current_stage if main else '—'}",
                    f"Stakes: {main.stakes if main else '—'}",
                    "Subplots: "
                    + (
                        "; ".join(f"{item.title} ({item.current_stage or 'open'})" for item in subplots)
                        or "none"
                    ),
                ]
            ),
        },
        {
            "name": "World state",
            "text": "\n".join(
                [
                    f"Location: {world.location if world else '—'}",
                    f"Time: {world.time_label if world else '—'}",
                    f"Atmosphere: {world.atmosphere if world else '—'}",
                    "Flags: "
                    + (
                        ", ".join(f"{key}={value}" for key, value in (world.flags or {}).items())
                        if world and world.flags
                        else "none"
                    ),
                ]
            ),
        },
        {
            "name": "Hindsight",
            "text": "\n".join(
                f"Scene {item.sequence}: {item.title or 'Untitled'} — {_scene_summary(item)}"
                for item in scenes
            )
            or "No scenes yet.",
        },
        {
            "name": "Current scene",
            "text": "\n".join(
                [
                    f"Title: {current.title if current else '—'}",
                    f"Goal: {(current.goal if current else None) or (main.current_stage if main else '—')}",
                    f"Conflict: {(current.conflict if current else None) or (main.stakes if main else '—')}",
                    f"Last choice: {selected.label if selected else 'none'}",
                    f"Body:\n{(current.body if current else '')}",
                ]
            ),
        },
        {
            "name": "Next-beat instruction",
            "text": (
                "Write the next scene from the selected choice. "
                "Keep character voice consistent. Update plot stage only if the beat warrants it. "
                "Return JSON for scene body, choices, and any flag changes."
            ),
        },
    ]
    record = context_record(
        purpose="next_scene",
        provider_id=story.provider or "",
        model_id=story.model or "",
        sections=sections,
        character_sheets=sheets,
        constraints=constraints,
    )
    return record


def assemble_debug(story: Story | None) -> dict[str, Any]:
    if story is None:
        return {
            "active": False,
            "story": None,
            "memory": {
                "scene_summaries": [],
                "facts": [],
                "unresolved_threads": [],
            },
            "last_context": None,
            "next_context": None,
        }

    plots = sorted(story.plots, key=lambda item: item.sort_order)
    main = next((item for item in plots if item.kind == "main"), None)
    subplots = [item for item in plots if item.kind != "main" and item.status != "resolved"]
    world = story.world_state
    scenes = sorted(story.scenes, key=lambda item: item.sequence)
    current = None
    if story.current_scene_id:
        current = next((item for item in scenes if item.id == story.current_scene_id), None)
    if current is None and scenes:
        current = scenes[-1]

    events: list[dict[str, str]] = [
        {
            "when": story.created_at.isoformat() if story.created_at else "",
            "text": f"Story started: {story.title or 'Untitled'}",
        }
    ]
    for scene in scenes:
        events.append(
            {
                "when": scene.created_at.isoformat() if scene.created_at else "",
                "text": f"Scene {scene.sequence}: {scene.title or 'Untitled'}",
            }
        )
        for choice in sorted(scene.choices, key=lambda item: item.sort_order):
            if choice.selected_at is not None:
                events.append(
                    {
                        "when": choice.selected_at.isoformat(),
                        "text": f"Choice: {choice.label}",
                    }
                )
    events = events[-12:]

    facts = []
    if world:
        if world.location:
            facts.append(f"Location is {world.location}")
        if world.time_label:
            facts.append(f"Time is {world.time_label}")
        for key, value in (world.flags or {}).items():
            facts.append(f"{key} = {value}")

    protagonist = next((item for item in story.characters if item.is_protagonist), None)
    supporting = [item for item in story.characters if not item.is_protagonist]
    supporting.sort(key=lambda item: item.sort_order)

    last_context = story.last_ai_context if isinstance(story.last_ai_context, dict) else None
    next_context = build_next_context(story)

    return {
        "active": True,
        "story": {
            "id": str(story.id),
            "title": story.title,
            "status": story.status.value if hasattr(story.status, "value") else story.status,
            "genres": story.genres or [],
            "tones": story.tones or [],
            "main_plot": None
            if main is None
            else {
                "title": main.title,
                "stage": main.current_stage,
                "stakes": main.stakes,
                "summary": main.summary,
                "status": main.status,
            },
            "subplots": [
                {
                    "title": item.title,
                    "stage": item.current_stage,
                    "stakes": item.stakes,
                    "status": item.status,
                }
                for item in subplots
            ],
            "scene": None
            if current is None
            else {
                "title": current.title,
                "goal": current.goal or (main.current_stage if main else None),
                "conflict": current.conflict or (main.stakes if main else None),
                "outcome": current.outcome,
                "location": current.location,
            },
            "world": None
            if world is None
            else {
                "location": world.location,
                "time": world.time_label,
                "atmosphere": world.atmosphere,
                "flags": world.flags or {},
            },
            "events": events,
            "protagonist": None
            if protagonist is None
            else {
                "name": protagonist.name,
                "summary": protagonist.summary,
                **(
                    lambda traits: {
                        **traits,
                        "goals": traits["goals"]
                        or ([main.current_stage] if main and main.current_stage else []),
                    }
                )(_traits(protagonist)),
            },
            "supporting": [
                {
                    "name": item.name,
                    "role": item.role,
                    "summary": item.summary,
                    **_traits(item),
                }
                for item in supporting
            ],
        },
        "memory": {
            "scene_summaries": [
                {
                    "sequence": item.sequence,
                    "title": item.title,
                    "summary": _scene_summary(item),
                }
                for item in scenes
            ],
            "facts": facts,
            "unresolved_threads": [
                {
                    "title": item.title,
                    "kind": item.kind,
                    "stage": item.current_stage,
                    "stakes": item.stakes,
                }
                for item in plots
                if item.status != "resolved"
            ],
        },
        "last_context": last_context,
        "next_context": next_context,
        "token_count": (next_context or {}).get("token_count") or 0,
    }


async def current_debug_payload(session: AsyncSession) -> dict[str, Any]:
    setup = await load_setup()
    story_id = setup.get("story_id")
    story = None
    if story_id:
        import uuid

        try:
            uid = uuid.UUID(str(story_id))
        except ValueError:
            uid = None
        if uid is not None:
            result = await session.execute(
                select(Story)
                .options(
                    selectinload(Story.characters),
                    selectinload(Story.plots),
                    selectinload(Story.world_state),
                    selectinload(Story.scenes).selectinload(Scene.choices),
                )
                .where(Story.id == uid)
            )
            story = result.scalar_one_or_none()
    payload = assemble_debug(story)
    payload["token_count"] = int((payload.get("next_context") or {}).get("token_count") or 0)
    return payload
