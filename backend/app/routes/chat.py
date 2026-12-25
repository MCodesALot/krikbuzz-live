
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User

from app.schemas.chat import (
    ChatRequest,
    ChatMessageResponse,
    ChatHistoryResponse,
)

from app.services.chat_service import (
    create_chat_message,
    get_chat_history,
)

from app.services.websocket_manager import manager


router = APIRouter(
    prefix="/api/matches",
    tags=["Chat"],
)


@router.post(
    "/{match_id}/chat",
    response_model=ChatMessageResponse,
    status_code=status.HTTP_201_CREATED,
)
async def send_chat_message(
    match_id: str,
    payload: ChatRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):

    message = await run_in_threadpool(
        create_chat_message,
        db,
        match_id,
        user,
        payload.text,
    )

    manager.broadcast(
        match_id,
        message.model_dump(mode="json"),
    )

    return message


@router.get(
    "/{match_id}/chat",
    response_model=ChatHistoryResponse,
)
def read_chat_history(
    match_id: str,
    limit: int = Query(default=50, ge=1, le=100),
    after_id: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):

    return get_chat_history(
        db=db,
        match_id=match_id,
        limit=limit,
        after_id=after_id,
    )
