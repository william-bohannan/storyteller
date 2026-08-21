from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import require_user
from app.core.database import get_session
from app.schemas.settings import ModelRead, ProviderRead, SettingsRead, SettingsUpdate
from app.services.providers import PROVIDERS, get_provider
from app.services.settings_store import get_ai_settings, save_ai_settings
from app.services.story_session import story_started

router = APIRouter(dependencies=[Depends(require_user)])


def _catalog() -> list[ProviderRead]:
    return [
        ProviderRead(
            id=spec.id,
            name=spec.name,
            configured=spec.configured,
            models=[ModelRead(id=item.id, name=item.name) for item in spec.models],
        )
        for spec in PROVIDERS.values()
    ]


@router.get("", response_model=SettingsRead)
async def read_settings(session: AsyncSession = Depends(get_session)) -> SettingsRead:
    current = await get_ai_settings()
    return SettingsRead(
        provider=current["provider"],
        model=current["model"],
        story_started=await story_started(session),
        providers=_catalog(),
    )


@router.put("", response_model=SettingsRead)
async def update_settings(
    payload: SettingsUpdate,
    session: AsyncSession = Depends(get_session),
) -> SettingsRead:
    spec = get_provider(payload.provider)
    if spec.model(payload.model) is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unknown model for {spec.name}: {payload.model}",
        )
    current = await save_ai_settings(payload.provider, payload.model)
    return SettingsRead(
        provider=current["provider"],
        model=current["model"],
        story_started=await story_started(session),
        providers=_catalog(),
    )
