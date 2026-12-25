import asyncio

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import Match
from app.schemas.match import BallResponse
from app.services.match_service import simulate_ball
from app.services.serialization import serialize_ball
from app.services.websocket_manager import manager


class MatchNotFoundError(Exception):
    pass


def persist_delivery(
    match_id: str,
    db: Session | None = None,
) -> BallResponse:

    def generate(session: Session) -> BallResponse:

        if session.get(Match, match_id) is None:
            raise MatchNotFoundError(match_id)

        ball = simulate_ball(
            db=session,
            match_id=match_id,
        )

        return serialize_ball(ball)

    if db is not None:
        return generate(db)

    with SessionLocal() as session:
        return generate(session)

def broadcast_leaderboard_update(
    match_id: str,
    ball: BallResponse,
) -> None:

    over_completed = (
        ball.is_legal
        and ball.legal_balls % 6 == 0
    )

    innings_may_have_ended = (
        ball.total_wickets == 10
        or ball.innings == 2
    )

    new_cycle_started = (
        ball.innings == 1
        and ball.over == 1
        and ball.ball_number == 1
    )

    if (
        over_completed
        or innings_may_have_ended
        or new_cycle_started
    ):

        manager.broadcast(
            match_id,
            {
                "type": "leaderboard",
                "match_id": match_id,
                "cycle_id": ball.cycle_id,
                "action": "refresh",
            },
        )

async def generate_and_broadcast(
    lock: asyncio.Lock,
    match_id: str = "demo",
    db: Session | None = None,
) -> BallResponse:

    async with lock:

        generated_at = datetime.now(timezone.utc)

        task = asyncio.create_task(
            asyncio.to_thread(
                persist_delivery,
                match_id,
                db,
            )
        )

        try:

            ball = await asyncio.shield(task)

        except asyncio.CancelledError:

            ball = await task

            message = ball.model_dump(mode="json")

            message["generated_at"] = (
                generated_at.isoformat()
            )

            manager.broadcast(match_id, message)

            broadcast_leaderboard_update(
                match_id,
                ball,
            )

            raise

        message = ball.model_dump(mode="json")

        message["generated_at"] = (
            generated_at.isoformat()
        )

        manager.broadcast(match_id, message)

        broadcast_leaderboard_update(
            match_id,
            ball,
        )

        return ball