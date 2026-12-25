import asyncio
import logging
import time

from app.config import get_settings
from app.database import SessionLocal
from app.services.match_service import initialize_demo_match
from app.services.delivery_service import generate_and_broadcast


logger = logging.getLogger(__name__)


def prepare_demo_match() -> None:
    with SessionLocal() as db:
        initialize_demo_match(db)


async def run_simulator(lock: asyncio.Lock) -> None:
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
                ball = await generate_and_broadcast(lock)

                logger.debug(
                    "Generated delivery with sequence %s",
                    ball.seq,
                )

            except Exception:
                logger.exception("Failed to generate delivery")

            elapsed = time.monotonic() - started_at

            await asyncio.sleep(
                max(0.1, interval - elapsed)
            )

    except asyncio.CancelledError:
        logger.info("Match simulator stopped")
        raise