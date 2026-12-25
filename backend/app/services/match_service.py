from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.models.match import Match
from sqlalchemy import select

from app.services.commentary_service import generate_commentary

from app.services.prediction_service import (
    settle_over_predictions,
    void_future_predictions,
)

from app.models.ball import Ball

from app.services.cricket_engine import (
    DeliveryOutcome,
    generate_delivery,
    apply_delivery,
    handle_match_progression,
    reset_completed_match,
)

DEMO_MATCH_ID = "demo"


def initialize_demo_match(db: Session) -> Match:
    existing_match = db.get(Match, DEMO_MATCH_ID)

    if existing_match is not None:
        return existing_match

    match = Match(
        id=DEMO_MATCH_ID,
        team_a="Bengaluru",
        team_b="Mumbai",
        total_overs=20,
        cycle_id=1,
        innings=1,
        runs=0,
        wickets=0,
        legal_balls=0,
        last_seq=0,
        status="live",
    )

    try:
        db.add(match)
        db.commit()

    except IntegrityError:
        db.rollback()

        existing_match = db.get(Match, DEMO_MATCH_ID)

        if existing_match is not None:
            return existing_match

        raise

    db.refresh(match)

    return match

def simulate_ball(
    db: Session,
    match_id: str = DEMO_MATCH_ID,
    outcome: DeliveryOutcome | None = None,
) -> Ball:

    try:

        match = db.scalar(
            select(Match)
            .where(Match.id == match_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )

        if match is None:
            raise ValueError("Match not found")

        if match.status == "completed":
            reset_completed_match(match)

        if outcome is None:
            outcome = generate_delivery()

        previous_innings = match.innings

        ball = apply_delivery(match, outcome)
        ball.commentary = generate_commentary(ball)

        over_completed = (
            ball.is_legal
            and ball.legal_balls % 6 == 0
        )

        handle_match_progression(match)

        innings_completed = (
            match.innings != previous_innings
            or match.status == "completed"
        )

        db.add(ball)

        db.flush()

        if over_completed or innings_completed:

            settle_over_predictions(db, ball)

        if innings_completed:

            void_future_predictions(db, ball)

        db.commit()

    except Exception:

        db.rollback()
        raise

    db.refresh(ball)

    return ball