import asyncio

from contextlib import suppress

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from sqlalchemy import select

from app.database import SessionLocal
from app.models import Match, Ball

from app.services.serialization import serialize_ball

from app.services.websocket_manager import (
    manager,
    ClientConnection,
)


router = APIRouter()

REPLAY_BATCH_SIZE = 200
SEND_TIMEOUT = 5.0


def get_latest_sequence(match_id: str) -> int | None:

    with SessionLocal() as db:

        match = db.get(Match, match_id)

        if match is None:
            return None

        return match.last_seq


def get_replay_batch(
    match_id: str,
    since: int,
    watermark: int,
) -> list[dict]:

    with SessionLocal() as db:

        balls = db.scalars(
            select(Ball)
            .where(
                Ball.match_id == match_id,
                Ball.seq > since,
                Ball.seq <= watermark,
            )
            .order_by(Ball.seq.asc())
            .limit(REPLAY_BATCH_SIZE)
        ).all()

        return [
            serialize_ball(ball).model_dump(mode="json")
            for ball in balls
        ]


async def send_event(
    connection: ClientConnection,
    message: dict,
) -> None:

    seq = message["seq"]

    if seq <= connection.last_seq:
        return

    if seq != connection.last_seq + 1:
        raise RuntimeError("Delivery sequence gap detected")

    await asyncio.wait_for(
        connection.websocket.send_json(message),
        timeout=SEND_TIMEOUT,
    )

    connection.last_seq = seq


async def replay_and_stream(
    connection: ClientConnection,
    watermark: int,
) -> None:

    # Replay historical deliveries first.

    while connection.last_seq < watermark:

        if connection.overflowed:
            raise RuntimeError("Client queue overflow")

        batch = await asyncio.to_thread(
            get_replay_batch,
            connection.match_id,
            connection.last_seq,
            watermark,
        )

        if not batch:
            raise RuntimeError("Missing historical deliveries")

        for message in batch:

            if connection.overflowed:
                raise RuntimeError("Client queue overflow")

            await send_event(connection, message)

    # Switch to live delivery streaming.

    while True:

        if connection.overflowed:
            raise RuntimeError("Client queue overflow")

        message = await connection.queue.get()

        if connection.overflowed:
            raise RuntimeError("Client queue overflow")

        await send_event(connection, message)


async def watch_disconnect(websocket: WebSocket) -> None:

    while True:
        message = await websocket.receive()

        if message["type"] == "websocket.disconnect":
            return


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):

    match_id = websocket.query_params.get(
        "matchId",
        "demo",
    )

    try:
        since = int(
            websocket.query_params.get("since", "0")
        )

        if since < 0:
            raise ValueError

    except ValueError:
        await websocket.close(code=1008)
        return

    connection = None
    tasks = set()

    try:

        # Register before reading the replay watermark
        # so new deliveries cannot be missed.

        connection = manager.register(
            websocket=websocket,
            match_id=match_id,
            since=since,
        )

        watermark = await asyncio.to_thread(
            get_latest_sequence,
            match_id,
        )

        if watermark is None or since > watermark:
            await websocket.close(code=1008)
            return

        await websocket.accept()

        sender_task = asyncio.create_task(
            replay_and_stream(
                connection,
                watermark,
            )
        )

        receiver_task = asyncio.create_task(
            watch_disconnect(websocket)
        )

        tasks = {sender_task, receiver_task}

        done, pending = await asyncio.wait(
            tasks,
            return_when=asyncio.FIRST_COMPLETED,
        )

        for task in done:
            task.result()

    except WebSocketDisconnect:
        pass

    except (RuntimeError, TimeoutError):
        with suppress(RuntimeError, WebSocketDisconnect):
            await websocket.close(code=1013)

    finally:

        if connection is not None:
            manager.disconnect(connection)

        for task in tasks:
            if not task.done():
                task.cancel()

        if tasks:
            await asyncio.gather(
                *tasks,
                return_exceptions=True,
            )