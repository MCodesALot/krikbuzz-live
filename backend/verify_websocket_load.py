
import asyncio
import json
import time
import statistics

from datetime import datetime, timezone

import httpx
import websockets


BASE_URL = "http://127.0.0.1:8000"
WS_URL = "ws://127.0.0.1:8000/ws"

CLIENT_COUNT = 50
BALL_COUNT = 10


async def get_latest_sequence():

    async with httpx.AsyncClient() as client:

        response = await client.get(
            f"{BASE_URL}/api/matches"
        )

        response.raise_for_status()

        match = next(
            match
            for match in response.json()["matches"]
            if match["id"] == "demo"
        )

        return match["last_seq"]


async def receive_ball(websocket):

    async with asyncio.timeout(15):

        while True:

            raw = await websocket.recv()

            # Record receipt time before JSON parsing.
            received_at = datetime.now(timezone.utc)

            message = json.loads(raw)

            # Ignore non-ball events without affecting
            # sequence tracking or latency measurements.
            if message.get("type") != "ball":
                continue

            return message, received_at


async def receive_deliveries(
    client_id,
    websocket,
    last_seq,
    start_seq,
):

    sequences = []
    latencies = []

    while len(sequences) < BALL_COUNT:

        ball, received_at = await receive_ball(
            websocket
        )

        seq = ball["seq"]

        assert seq == last_seq + 1, (
            f"Client {client_id}: "
            f"Expected {last_seq + 1}, got {seq}"
        )

        last_seq = seq

        # Ignore deliveries generated before
        # all clients were connected.

        if seq <= start_seq:
            continue

        assert "generated_at" in ball, (
            f"Client {client_id}: "
            "Missing generation timestamp"
        )

        generated_at = datetime.fromisoformat(
            ball["generated_at"].replace("Z", "+00:00")
        )

        latency = (
            received_at - generated_at
        ).total_seconds() * 1000

        sequences.append(seq)
        latencies.append(latency)

    return {
        "client_id": client_id,
        "sequences": sequences,
        "latencies": latencies,
    }


async def main():

    print("=" * 55)
    print("KRIKBUZZ LIVE - WEBSOCKET LOAD TEST")
    print("=" * 55)

    print("Target clients:", CLIENT_COUNT)
    print("Deliveries per client:", BALL_COUNT)
    print("Connecting clients...")

    started_at = time.perf_counter()

    connections = []

    try:

        # Use one initial sequence for all clients.

        initial_seq = await get_latest_sequence()

        uri = (
            f"{WS_URL}?matchId=demo"
            f"&since={initial_seq}"
        )

        connection_results = await asyncio.gather(
            *[
                websockets.connect(
                    uri,
                    open_timeout=30,
                    max_queue=256,
                )
                for _ in range(CLIENT_COUNT)
            ],
            return_exceptions=True,
        )

        connections = [
            result
            for result in connection_results
            if not isinstance(result, BaseException)
        ]

        assert len(connections) == CLIENT_COUNT, (
            f"Only {len(connections)} clients connected"
        )

        print(
            f"Connected clients: "
            f"{len(connections)}/{CLIENT_COUNT}"
        )

        # Start measuring only after every client
        # has established its connection.

        start_seq = await get_latest_sequence()

        print("Measurement starting sequence:", start_seq)
        print("Receiving deliveries...\n")

        results = await asyncio.gather(
            *[
                receive_deliveries(
                    client_id=index + 1,
                    websocket=websocket,
                    last_seq=initial_seq,
                    start_seq=start_seq,
                )
                for index, websocket
                in enumerate(connections)
            ]
        )

        expected_sequences = list(
            range(
                start_seq + 1,
                start_seq + BALL_COUNT + 1,
            )
        )

        all_latencies = []

        for result in results:

            assert (
                result["sequences"]
                == expected_sequences
            )

            all_latencies.extend(
                result["latencies"]
            )

            print(
                f"Client {result['client_id']:02d}: "
                f"{len(result['sequences'])} deliveries | "
                f"Max latency: "
                f"{max(result['latencies']):.2f} ms"
            )

        expected_events = CLIENT_COUNT * BALL_COUNT
        received_events = len(all_latencies)

        within_limit = sum(
            0 <= latency <= 1000
            for latency in all_latencies
        )

        negative_latencies = sum(
            latency < 0
            for latency in all_latencies
        )

        sorted_latencies = sorted(all_latencies)

        p95_index = (
            (95 * len(sorted_latencies) + 99) // 100
        ) - 1

        p95 = sorted_latencies[p95_index]

        elapsed = time.perf_counter() - started_at

        print("\n" + "=" * 55)
        print("LOAD TEST RESULTS")
        print("=" * 55)

        print("Connected clients:", len(connections))
        print("Expected event receptions:", expected_events)
        print("Actual event receptions:", received_events)

        print(
            f"Delivery success rate: "
            f"{received_events / expected_events * 100:.2f}%"
        )

        print("Missing deliveries: 0")
        print("Duplicate deliveries: 0")
        print("Out-of-order deliveries: 0")

        print(
            f"Average latency: "
            f"{statistics.mean(all_latencies):.2f} ms"
        )

        print(
            f"Median latency: "
            f"{statistics.median(all_latencies):.2f} ms"
        )

        print(f"P95 latency: {p95:.2f} ms")

        print(
            f"Maximum latency: "
            f"{max(all_latencies):.2f} ms"
        )

        print(
            f"Within one second: "
            f"{within_limit}/{expected_events}"
        )

        print("Negative latency samples:", negative_latencies)

        print(f"Total test duration: {elapsed:.2f}s")

        assert received_events == expected_events

        assert negative_latencies == 0, (
            "Possible server/client clock mismatch"
        )

        assert within_limit == expected_events, (
            "One or more deliveries exceeded one second"
        )

        print("\nSUCCESS: All load test requirements passed.")

    finally:

        await asyncio.gather(
            *[
                websocket.close()
                for websocket in connections
            ],
            return_exceptions=True,
        )


if __name__ == "__main__":
    asyncio.run(main())
