from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from datetime import datetime, timezone
from sqlalchemy import func

from app.models import Match, Ball, Prediction, User
from app.schemas.prediction import PredictionRequest

from sqlalchemy import case

from app.schemas.prediction import (
    LeaderboardEntry,
    LeaderboardResponse,
)

def get_predictable_over(
    db: Session,
    match: Match,
) -> int | None:

    if match.status != "live":
        return None

    current_over = (match.legal_balls // 6) + 1

    first_delivery = db.scalar(
        select(Ball.id)
        .where(
            Ball.match_id == match.id,
            Ball.cycle_id == match.cycle_id,
            Ball.innings == match.innings,
            Ball.over == current_over,
        )
        .limit(1)
    )

    if first_delivery is not None:
        predictable_over = current_over + 1
    else:
        predictable_over = current_over

    if predictable_over > match.total_overs:
        return None

    return predictable_over


def submit_prediction(
    db: Session,
    match_id: str,
    user: User,
    payload: PredictionRequest,
) -> Prediction:

    if user.role != "fan":
        raise HTTPException(
            status_code=403,
            detail="Only fans can submit predictions",
        )

    try:
        match = db.scalar(
            select(Match)
            .where(Match.id == match_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )

        if match is None:
            raise HTTPException(
                status_code=404,
                detail="Match not found",
            )

        if match.status != "live":
            raise HTTPException(
                status_code=409,
                detail="Match is not currently live",
            )

        if payload.innings != match.innings:
            raise HTTPException(
                status_code=409,
                detail="Predictions must target the current innings",
            )

        existing_prediction = db.scalar(
            select(Prediction).where(
                Prediction.user_id == user.id,
                Prediction.match_id == match_id,
                Prediction.cycle_id == match.cycle_id,
                Prediction.innings == payload.innings,
                Prediction.over == payload.over,
            )
        )

        if existing_prediction is not None:
            raise HTTPException(
                status_code=409,
                detail="You have already predicted this over",
            )

        predictable_over = get_predictable_over(db, match)

        if predictable_over is None:
            raise HTTPException(
                status_code=409,
                detail="No upcoming over is available for predictions",
            )

        if payload.over != predictable_over:
            raise HTTPException(
                status_code=409,
                detail=(
                    f"Predictions are currently open "
                    f"only for over {predictable_over}"
                ),
            )

        prediction = Prediction(
            user_id=user.id,
            match_id=match_id,
            cycle_id=match.cycle_id,
            innings=payload.innings,
            over=payload.over,
            bucket=payload.bucket,
            status="pending",
            points=0,
        )

        db.add(prediction)
        db.commit()
        db.refresh(prediction)

        return prediction

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Prediction conflicts with an existing record",
        )

    except Exception:
        db.rollback()
        raise

BUCKET_ORDER = {
    "0-5": 0,
    "6-10": 1,
    "11+": 2,
}


def get_run_bucket(runs: int) -> str:

    if runs < 0:
        raise ValueError("Runs cannot be negative")

    if runs <= 5:
        return "0-5"

    if runs <= 10:
        return "6-10"

    return "11+"


def calculate_prediction_points(
    predicted_bucket: str,
    actual_runs: int,
) -> int:

    actual_bucket = get_run_bucket(actual_runs)

    difference = abs(
        BUCKET_ORDER[predicted_bucket]
        - BUCKET_ORDER[actual_bucket]
    )

    if difference == 0:
        return 10

    if difference == 1:
        return 3

    return 0


def settle_over_predictions(
    db: Session,
    ball: Ball,
) -> int:

    actual_runs = db.scalar(
        select(
            func.coalesce(
                func.sum(Ball.runs + Ball.extras),
                0,
            )
        ).where(
            Ball.match_id == ball.match_id,
            Ball.cycle_id == ball.cycle_id,
            Ball.innings == ball.innings,
            Ball.over == ball.over,
        )
    )

    predictions = db.scalars(
        select(Prediction).where(
            Prediction.match_id == ball.match_id,
            Prediction.cycle_id == ball.cycle_id,
            Prediction.innings == ball.innings,
            Prediction.over == ball.over,
            Prediction.status == "pending",
        )
    ).all()

    settled_at = datetime.now(timezone.utc)

    for prediction in predictions:

        prediction.actual_runs = actual_runs

        prediction.points = calculate_prediction_points(
            prediction.bucket,
            actual_runs,
        )

        prediction.status = "settled"
        prediction.settled_at = settled_at

    return len(predictions)


def void_future_predictions(
    db: Session,
    ball: Ball,
) -> int:

    predictions = db.scalars(
        select(Prediction).where(
            Prediction.match_id == ball.match_id,
            Prediction.cycle_id == ball.cycle_id,
            Prediction.innings == ball.innings,
            Prediction.over > ball.over,
            Prediction.status == "pending",
        )
    ).all()

    settled_at = datetime.now(timezone.utc)

    for prediction in predictions:

        prediction.status = "void"
        prediction.points = 0
        prediction.actual_runs = None
        prediction.settled_at = settled_at

    return len(predictions)

def get_leaderboard(
    db: Session,
    match_id: str,
) -> LeaderboardResponse:

    match = db.get(Match, match_id)

    if match is None:
        raise HTTPException(
            status_code=404,
            detail="Match not found",
        )

    cycle_id = match.cycle_id

    total_points = func.coalesce(
        func.sum(Prediction.points),
        0,
    ).label("points")

    total_predictions = func.count(
        Prediction.id
    ).label("total_predictions")

    correct_predictions = func.sum(
        case(
            (Prediction.points == 10, 1),
            else_=0,
        )
    ).label("correct_predictions")

    rows = db.execute(
        select(
            User.id.label("user_id"),
            User.name.label("name"),
            total_points,
            total_predictions,
            correct_predictions,
        )
        .join(
            Prediction,
            Prediction.user_id == User.id,
        )
        .where(
            Prediction.match_id == match_id,
            Prediction.cycle_id == cycle_id,
            Prediction.status == "settled",
        )
        .group_by(
            User.id,
            User.name,
        )
        .order_by(
            total_points.desc(),
            correct_predictions.desc(),
            User.id.asc(),
        )
    ).all()

    leaderboard = []

    for rank, row in enumerate(rows, start=1):

        leaderboard.append(
            LeaderboardEntry(
                rank=rank,
                user_id=row.user_id,
                name=row.name,
                points=int(row.points),
                total_predictions=int(
                    row.total_predictions
                ),
                correct_predictions=int(
                    row.correct_predictions
                ),
            )
        )

    return LeaderboardResponse(
        match_id=match_id,
        cycle_id=cycle_id,
        leaderboard=leaderboard,
    )