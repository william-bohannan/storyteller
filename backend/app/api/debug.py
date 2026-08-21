from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import require_user
from app.core.config import settings
from app.core.database import get_session
from app.services.debug import current_debug_payload

router = APIRouter(dependencies=[Depends(require_user)])


@router.get("/story")
async def story_debug(session: AsyncSession = Depends(get_session)) -> dict:
    if not settings.debug:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
    return await current_debug_payload(session)
