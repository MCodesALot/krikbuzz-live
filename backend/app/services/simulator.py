import asyncio
import logging
import time

from app.config import get_settings
from app.database import SessionLocal
from app.services.match_service import (
    initialize_demo_match,
    simulate_ball,
)


logger = logging.getLogger(__name__)


def prepare_demo_match() -> None:
    with SessionLocal() as db:
        initialize_demo_match(db)


def generate_next_ball() -> int:
    with SessionLocal() as db:
        ball = simulate_ball(db)
        return ball.seq


async def run_simulator() -> None:
    settings = get_settings()
    interval = settings.BALL_INTERVAL_SECONDS

    if interval <= 0:
        raise ValueError("Ball interval must be positive")

    logger.info(
        "Match simulator started with %.2f-second interval",
        interval,
    )

    try:
        while True:
            started_at = time.monotonic()

            try:
                seq = await asyncio.to_thread(
                    generate_next_ball
                )

                logger.debug(
                    "Generated delivery with sequence %s",
                    seq,
                )

            except Exception:
                logger.exception(
                    "Failed to generate delivery"
                )

            elapsed = time.monotonic() - started_at

            await asyncio.sleep(
                max(0.1, interval - elapsed)
            )

    except asyncio.CancelledError:
        logger.info("Match simulator stopped")
        raise