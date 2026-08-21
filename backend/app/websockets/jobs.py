import asyncio
import json
import uuid

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.core.auth import COOKIE_NAME, parse_session_token
from app.core.database import SessionLocal
from app.models.story import Story
from app.services.progress import get_redis, story_channel, story_payload

router = APIRouter()


@router.websocket("/ws/stories/{story_id}")
async def story_progress(websocket: WebSocket, story_id: uuid.UUID) -> None:
    token = websocket.cookies.get(COOKIE_NAME)
    authorization = websocket.headers.get("authorization")
    if authorization and authorization.lower().startswith("bearer "):
        token = authorization[7:].strip()
    await websocket.accept()
    if parse_session_token(token) is None:
        await websocket.close(code=4401, reason="Not authenticated")
        return

    async with SessionLocal() as session:
        story = await session.get(Story, story_id)
        if story is None:
            await websocket.close(code=1008, reason="Story not found")
            return
        await websocket.send_json(story_payload(story))
        if story.status.value in {"complete", "failed"}:
            await websocket.close()
            return

    client = await get_redis()
    pubsub = client.pubsub()
    await pubsub.subscribe(story_channel(story_id))
    try:
        while True:
            message = await pubsub.get_message(
                ignore_subscribe_messages=True, timeout=1.0
            )
            if message and message.get("type") == "message":
                data = json.loads(message["data"])
                await websocket.send_json(data)
                if data.get("status") in {"complete", "failed"}:
                    break
            try:
                await asyncio.wait_for(websocket.receive_text(), timeout=0.01)
            except TimeoutError:
                continue
    except WebSocketDisconnect:
        pass
    finally:
        await pubsub.unsubscribe(story_channel(story_id))
        await pubsub.aclose()
