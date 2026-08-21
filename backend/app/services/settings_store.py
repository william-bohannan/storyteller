from __future__ import annotations

import json

from app.services.progress import get_redis
from app.services.providers import (
    ProviderId,
    default_provider_id,
    get_provider,
    normalize_selection,
)

SETTINGS_KEY = "jarvis:ai_settings"


async def get_ai_settings() -> dict[str, str]:
    client = await get_redis()
    raw = await client.get(SETTINGS_KEY)
    provider = default_provider_id()
    model = get_provider(provider).default_model
    if raw:
        try:
            data = json.loads(raw)
            provider = str(data.get("provider") or provider)
            model = str(data.get("model") or model)
        except (TypeError, ValueError, json.JSONDecodeError):
            pass
    try:
        provider, model, _ = normalize_selection(provider, model)
    except ValueError:
        provider = default_provider_id()
        model = get_provider(provider).default_model
        provider, model, _ = normalize_selection(provider, model)
    return {"provider": provider, "model": model}


async def save_ai_settings(provider: ProviderId | str, model: str) -> dict[str, str]:
    provider, model, _ = normalize_selection(str(provider), model)
    payload = {"provider": provider, "model": model}
    client = await get_redis()
    await client.set(SETTINGS_KEY, json.dumps(payload))
    return payload
