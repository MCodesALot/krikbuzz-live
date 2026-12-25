from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import User

from app.schemas.prediction import (
    PredictionRequest,
    PredictionResponse,
    LeaderboardResponse,
)

from app.services.prediction_service import (
    submit_prediction,
    get_leaderboard,
)


router = APIRouter(
    prefix="/api/matches",
    tags=["Predictions"],
)


@router.post(
    "/{match_id}/predictions",
    response_model=PredictionResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_prediction(
    match_id: str,
    payload: PredictionRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):

    return submit_prediction(
        db=db,
        match_id=match_id,
        user=user,
        payload=payload,
    )


@router.get(
    "/{match_id}/leaderboard",
    response_model=LeaderboardResponse,
)
def read_leaderboard(
    match_id: str,
    db: Session = Depends(get_db),
):

    return get_leaderboard(
        db=db,
        match_id=match_id,
    )