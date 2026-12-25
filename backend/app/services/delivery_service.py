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

            raise

        message = ball.model_dump(mode="json")

        message["generated_at"] = (
            generated_at.isoformat()
        )

        manager.broadcast(match_id, message)

        return ball