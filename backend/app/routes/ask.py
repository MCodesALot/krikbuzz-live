from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User

from app.schemas.ask import (
    AskRequest,
    AskResponse,
)

from app.services.ask_service import ask_match


router = APIRouter(
    prefix="/api/matches",
    tags=["Ask the Match"],
)


@router.post(
    "/{match_id}/ask",
    response_model=AskResponse,
)
def ask_match_question(
    match_id: str,
    payload: AskRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    answer = ask_match(
        db=db,
        match_id=match_id,
        user=user,
        question=payload.question,
    )

    return AskResponse(answer=answer)