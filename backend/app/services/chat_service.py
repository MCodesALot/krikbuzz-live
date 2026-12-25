
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.chat_message import ChatMessage
from app.models.match import Match
from app.models.user import User

from app.schemas.chat import (
    ChatMessageResponse,
    ChatHistoryResponse,
)

from app.services.rate_limiter import chat_rate_limiter
from app.services.moderation_service import moderate_message
from app.services.llm_service import LLMServiceError


def serialize_chat_message(
    message: ChatMessage,
    name: str,
) -> ChatMessageResponse:

    return ChatMessageResponse(
        id=message.id,
        match_id=message.match_id,
        user_id=message.user_id,
        name=name,
        text=message.text,
        created_at=message.created_at,
    )


def create_chat_message(
    db: Session,
    match_id: str,
    user: User,
    text: str,
) -> ChatMessageResponse:

    match = db.get(Match, match_id)

    if match is None:
        raise HTTPException(
            status_code=404,
            detail="Match not found",
        )

    user_id = user.id
    user_name = user.name

    allowed, retry_after = chat_rate_limiter.allow(
        user_id
    )

    if not allowed:
        raise HTTPException(
            status_code=429,
            detail="Too many messages. Please slow down.",
            headers={
                "Retry-After": str(retry_after),
            },
        )

    # Release the database transaction before
    # waiting for the external AI service.
    db.rollback()

    try:
        approved = moderate_message(text)

    except LLMServiceError:
        raise HTTPException(
            status_code=503,
            detail=(
                "Chat moderation is temporarily "
                "unavailable. Please try again later."
            ),
        )

    if not approved:
        raise HTTPException(
            status_code=422,
            detail="Message rejected by AI moderation",
        )

    message = ChatMessage(
        match_id=match_id,
        user_id=user_id,
        text=text,
    )

    try:
        db.add(message)
        db.commit()
        db.refresh(message)

    except Exception:
        db.rollback()
        raise

    return serialize_chat_message(
        message,
        user_name,
    )


def get_chat_history(
    db: Session,
    match_id: str,
    limit: int = 50,
    after_id: int = 0,
) -> ChatHistoryResponse:

    match = db.get(Match, match_id)

    if match is None:
        raise HTTPException(
            status_code=404,
            detail="Match not found",
        )

    query = (
        select(ChatMessage, User.name)
        .join(User, ChatMessage.user_id == User.id)
        .where(ChatMessage.match_id == match_id)
    )

    if after_id > 0:

        query = (
            query
            .where(ChatMessage.id > after_id)
            .order_by(ChatMessage.id.asc())
            .limit(limit)
        )

        rows = db.execute(query).all()

    else:

        query = (
            query
            .order_by(ChatMessage.id.desc())
            .limit(limit)
        )

        rows = list(
            reversed(db.execute(query).all())
        )

    messages = [
        serialize_chat_message(message, name)
        for message, name in rows
    ]

    return ChatHistoryResponse(
        messages=messages,
    )
