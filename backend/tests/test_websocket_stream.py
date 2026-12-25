
import asyncio

from unittest.mock import AsyncMock

from app.routes import websocket as ws_routes
from app.services.websocket_manager import ClientConnection


def test_replay_and_mixed_live_events(monkeypatch):

    async def run_test():

        socket = AsyncMock()

        connection = ClientConnection(
            websocket=socket,
            match_id="demo",
            last_seq=10,
        )

        historical_ball = {
            "type": "ball",
            "seq": 11,
        }

        leaderboard_event = {
            "type": "leaderboard",
            "match_id": "demo",
            "cycle_id": 1,
            "action": "refresh",
        }

        live_ball = {
            "type": "ball",
            "seq": 12,
        }

        def mock_replay_batch(match_id, since, watermark):

            assert match_id == "demo"
            assert since == 10
            assert watermark == 11

            return [historical_ball]

        monkeypatch.setattr(
            ws_routes,
            "get_replay_batch",
            mock_replay_batch,
        )

        finished = asyncio.Event()

        async def capture_event(message):

            if message == live_ball:
                finished.set()

        socket.send_json.side_effect = capture_event

        # Duplicate historical ball in the live queue.
        connection.queue.put_nowait(historical_ball)

        # Non-ball notification.
        connection.queue.put_nowait(leaderboard_event)

        # Next live delivery.
        connection.queue.put_nowait(live_ball)

        task = asyncio.create_task(
            ws_routes.replay_and_stream(
                connection,
                watermark=11,
            )
        )

        try:

            await asyncio.wait_for(
                finished.wait(),
                timeout=2,
            )

            # Allow the final send operation to complete.
            await asyncio.wait_for(
                connection_sequence_updated(connection),
                timeout=2,
            )

            messages = [
                call.args[0]
                for call in socket.send_json.await_args_list
            ]

            assert messages == [
                historical_ball,
                leaderboard_event,
                live_ball,
            ]

            assert connection.last_seq == 12

        finally:

            task.cancel()

            await asyncio.gather(
                task,
                return_exceptions=True,
            )

    asyncio.run(run_test())


async def connection_sequence_updated(connection):

    while connection.last_seq != 12:
        await asyncio.sleep(0.001)
