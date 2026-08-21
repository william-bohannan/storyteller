from __future__ import annotations

import json
import re
from pathlib import Path

import httpx
from openai import AsyncOpenAI

from app.core.config import settings
from app.schemas.seed import StorySeed
from app.services.providers import ModelApi, get_provider, normalize_selection
from app.services.settings_store import get_ai_settings
from app.services.story_session import load_setup

_clients: dict[str, AsyncOpenAI] = {}


class AINotConfiguredError(RuntimeError):
    pass


def get_client(provider_id: str = "xai") -> AsyncOpenAI:
    spec = get_provider(provider_id)
    if not spec.api_key:
        env_name = "ZEN_API_KEY" if spec.id == "zen" else "XAI_API_KEY"
        raise AINotConfiguredError(
            f"{spec.name} is not configured. Set {env_name} in .env."
        )
    client = _clients.get(spec.id)
    if client is None:
        client = AsyncOpenAI(
            api_key=spec.api_key,
            base_url=spec.base_url,
            timeout=120.0,
        )
        _clients[spec.id] = client
    return client


async def _complete(provider_id: str, model_id: str, api: ModelApi, prompt: str) -> str:
    client = get_client(provider_id)
    if api == "chat":
        response = await client.chat.completions.create(
            model=model_id,
            messages=[{"role": "user", "content": prompt}],
        )
        return (response.choices[0].message.content or "").strip()
    response = await client.responses.create(model=model_id, input=prompt)
    return (response.output_text or "").strip()


async def generate_story_copy(prompt: str) -> dict[str, str]:
    current = await get_ai_settings()
    provider_id, model_id, model = normalize_selection(
        current["provider"], current["model"]
    )
    setup = await load_setup()
    details = []
    if setup.get("player_name"):
        details.append(f"Reader's name: {setup['player_name']}")
    if setup.get("genres"):
        details.append("Genre: " + ", ".join(setup["genres"]))
    if setup.get("tones"):
        details.append("Tone: " + ", ".join(setup["tones"]))
    if setup.get("main_character"):
        details.append(f"Main character: {setup['main_character']}")
    if setup.get("starting_situation"):
        details.append(f"Starting situation: {setup['starting_situation']}")
    brief = "\n".join(details)
    instruction = (
        "Write a short story from this setup. "
        "Reply with JSON only, no markdown, matching this shape: "
        '{"title": "...", "body": "...", "image_prompt": "..."}. '
        "body should be 3-8 short paragraphs, ready to read aloud. "
        "image_prompt should describe a single illustration of the story. "
        f"{brief}\n"
        f"Additional prompt: {prompt}"
    )
    text = await _complete(provider_id, model_id, model.api, instruction)
    return _parse_story_json(text, prompt)


async def generate_illustration(image_prompt: str, dest: Path) -> str:
    client = get_client("xai")
    response = await client.images.generate(
        model=settings.xai_image_model,
        prompt=image_prompt,
        n=1,
    )
    url = response.data[0].url
    if not url:
        b64 = getattr(response.data[0], "b64_json", None)
        if not b64:
            raise RuntimeError("Image generation returned no url or b64 data")
        import base64

        dest.write_bytes(base64.b64decode(b64))
        return f"/media/images/{dest.name}"

    async with httpx.AsyncClient(timeout=120.0) as http:
        image = await http.get(url)
        image.raise_for_status()
        dest.write_bytes(image.content)
    return f"/media/images/{dest.name}"


async def synthesize_speech(text: str, voice_id: str, dest: Path) -> str:
    if not settings.xai_api_key:
        raise AINotConfiguredError(
            "XAI_API_KEY is not set. Add it to .env (https://console.x.ai)."
        )
    async with httpx.AsyncClient(timeout=120.0) as http:
        response = await http.post(
            f"{settings.xai_base_url.rstrip('/')}/tts",
            headers={
                "Authorization": f"Bearer {settings.xai_api_key}",
                "Content-Type": "application/json",
            },
            json={
                "text": text[:15000],
                "voice_id": voice_id or "eve",
                "language": "en",
            },
        )
        response.raise_for_status()
        dest.write_bytes(response.content)
    return f"/media/audio/{dest.name}"


def _extract_json_object(text: str) -> dict:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start == -1 or end == -1 or end <= start:
        raise ValueError("AI response did not contain JSON")
    return json.loads(cleaned[start : end + 1])


def estimate_tokens(text: str) -> int:
    return max(1, (len(text) + 3) // 4)


def context_record(
    purpose: str,
    provider_id: str,
    model_id: str,
    sections: list[dict[str, str]],
    character_sheets: list[str],
    constraints: list[str],
) -> dict:
    blob = "\n\n".join(
        [section.get("text") or "" for section in sections]
        + character_sheets
        + constraints
    )
    return {
        "purpose": purpose,
        "provider": provider_id,
        "model": model_id,
        "sections": sections,
        "character_sheets": character_sheets,
        "constraints": constraints,
        "token_count": estimate_tokens(blob),
    }


async def generate_story_seed(setup: dict) -> tuple[StorySeed, dict]:
    current = await get_ai_settings()
    provider_id, model_id, model = normalize_selection(
        current["provider"], current["model"]
    )
    player_name = str(setup.get("player_name") or "").strip()
    instruction = f"""You are the story engine for an interactive fiction game.
Create a structured story seed from the player's answers.
Reply with JSON only, no markdown, matching this exact shape:
{{
  "title": "string",
  "synopsis": "2-4 sentences",
  "main_plot": {{
    "title": "string",
    "summary": "string",
    "current_stage": "what is happening now",
    "stakes": "what is at risk"
  }},
  "subplots": [
    {{"title": "string", "summary": "string", "current_stage": "string", "stakes": "string"}}
  ],
  "protagonist": {{
    "name": "{player_name}",
    "role": "protagonist",
    "summary": "short blurb",
    "profile": "full character profile using the player's name as the protagonist"
  }},
  "supporting_characters": [
    {{"name": "string", "role": "supporting", "summary": "string", "profile": "string"}}
  ],
  "world_state": {{
    "location": "where we are",
    "time": "when it is",
    "atmosphere": "mood of the world right now",
    "flags": {{"example_flag": "value"}}
  }},
  "first_scene": {{
    "title": "string",
    "body": "detailed opening scene in 3-6 short paragraphs, second person or close third, ready to show the player",
    "location": "string"
  }},
  "opening_choices": [
    {{"label": "short player-facing choice", "consequence": "what this choice leans toward"}}
  ]
}}
Rules:
- The protagonist's name MUST be {player_name}.
- Include 1 or 2 subplots.
- Include 2 to 4 supporting characters.
- Include 3 or 4 opening choices.
- first_scene.body is the text the player will read. Make it vivid and complete.
- Genre: {", ".join(setup.get("genres") or [])}
- Tone: {", ".join(setup.get("tones") or [])}
- Character as described by the player: {setup.get("main_character") or ""}
- Starting situation: {setup.get("starting_situation") or ""}
"""
    text = await _complete(provider_id, model_id, model.api, instruction)
    data = _extract_json_object(text)
    seed = StorySeed.model_validate(data)
    if player_name:
        seed.protagonist.name = player_name
        seed.protagonist.role = "protagonist"
    if not seed.first_scene.body.strip():
        raise ValueError("AI seed was missing the first scene")
    if not seed.opening_choices:
        raise ValueError("AI seed was missing opening choices")
    seed.opening_choices = [item for item in seed.opening_choices if item.label.strip()]
    if not seed.opening_choices:
        raise ValueError("AI seed was missing opening choices")
    player_sheet = (
        f"Player name: {player_name}\n"
        f"Character: {setup.get('main_character') or ''}\n"
        f"Situation: {setup.get('starting_situation') or ''}"
    )
    constraints = [
        f"Genre: {', '.join(setup.get('genres') or [])}",
        f"Tone: {', '.join(setup.get('tones') or [])}",
        "Reply with JSON only",
        f"Protagonist name must be {player_name}" if player_name else "Use the player's name as protagonist",
    ]
    context = context_record(
        purpose="generate_story_seed",
        provider_id=provider_id,
        model_id=model_id,
        sections=[
            {"name": "Engine instruction", "text": instruction},
        ],
        character_sheets=[player_sheet],
        constraints=constraints,
    )
    return seed, context


def _parse_story_json(text: str, prompt: str) -> dict[str, str]:
    match = re.search(r"\{.*\}", text, re.DOTALL)
    raw = match.group(0) if match else text
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return {
            "title": prompt[:80],
            "body": text,
            "image_prompt": prompt,
        }
    return {
        "title": str(data.get("title") or prompt[:80]),
        "body": str(data.get("body") or text),
        "image_prompt": str(data.get("image_prompt") or prompt),
    }
