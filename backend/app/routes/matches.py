from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
)
from app.models.user import User
from app.dependencies import require_admin
from app.schemas.match import BallResponse
from app.services.match_service import simulate_ball

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Match, Ball

from app.schemas.match import (
    MatchListResponse,
    BallHistoryResponse,
)

from app.services.serialization import (
    serialize_match,
    serialize_ball,
)


router = APIRouter(
    prefix="/api/matches",
    tags=["Matches"],
)


@router.get("", response_model=MatchListResponse)
def get_matches(db: Session = Depends(get_db)):

    matches = db.scalars(
        select(Match).order_by(Match.id)
    ).all()

    return MatchListResponse(
        matches=[
            serialize_match(match)
            for match in matches
        ]
    )


@router.get(
    "/{match_id}/balls",
    response_model=BallHistoryResponse,
)
def get_ball_history(
    match_id: str,
    since: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):

    match = db.get(Match, match_id)

    if match is None:
        raise HTTPException(
            status_code=404,
            detail="Match not found",
        )

    balls = db.scalars(
        select(Ball)
        .where(
            Ball.match_id == match_id,
            Ball.seq > since,
        )
        .order_by(Ball.seq.asc())
    ).all()

    return BallHistoryResponse(
        balls=[
            serialize_ball(ball)
            for ball in balls
        ]
    )

@router.post(
    "/{match_id}/simulate",
    response_model=BallResponse,
)
def simulate_match_ball(
    match_id: str,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):

    if db.get(Match, match_id) is None:
        raise HTTPException(
            status_code=404,
            detail="Match not found",
        )

    ball = simulate_ball(
        db=db,
        match_id=match_id,
    )

    return serialize_ball(ball)