import asyncio
import json
import time
import statistics

from datetime import datetime, timezone

import httpx
import websockets


BASE_URL = "https://krikbuzz-live-le7h.onrender.com"
WS_URL = "wss://krikbuzz-live-le7h.onrender.com/ws"

CLIENT_COUNT = 50
BALL_COUNT = 10


async def get_latest_sequence():
    async with httpx.AsyncClient(timeout=90) as client:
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
    async with asyncio.timeout(30):
        while True:
            raw = await websocket.recv()

            received_monotonic = time.perf_counter()
            received_utc = datetime.now(timezone.utc)

            message = json.loads(raw)

            if message.get("type") != "ball":
                continue

            return (
                message,
                received_monotonic,
                received_utc,
            )


async def receive_deliveries(
    client_id,
    websocket,
    last_seq,
    start_seq,
):
    sequences = []
    receipt_times = {}
    estimated_latencies = []

    while len(sequences) < BALL_COUNT:
        ball, received_at, received_utc = (
            await receive_ball(websocket)
        )

        seq = ball["seq"]

        assert seq == last_seq + 1, (
            f"Client {client_id}: "
            f"Expected {last_seq + 1}, got {seq}"
        )

        last_seq = seq

        if seq <= start_seq:
            continue

        sequences.append(seq)
        receipt_times[seq] = received_at

        if "generated_at" in ball:
            generated_at = datetime.fromisoformat(
                ball["generated_at"].replace(
                    "Z", "+00:00"
                )
            )

            estimated_latencies.append(
                (
                    received_utc - generated_at
                ).total_seconds() * 1000
            )

    return {
        "client_id": client_id,
        "sequences": sequences,
        "receipt_times": receipt_times,
        "estimated_latencies": estimated_latencies,
    }


def percentile_95(values):
    ordered = sorted(values)

    index = (
        (95 * len(ordered) + 99) // 100
    ) - 1

    return ordered[index]


async def main():
    print("=" * 60)
    print("KRIKBUZZ LIVE - PRODUCTION LOAD TEST")
    print("=" * 60)

    print("Deployment:", BASE_URL)
    print("Target clients:", CLIENT_COUNT)
    print("Deliveries per client:", BALL_COUNT)
    print("Checking deployment...")

    started_at = time.perf_counter()
    connections = []
    receiver_tasks = []

    try:
        initial_seq = await get_latest_sequence()

        uri = (
            f"{WS_URL}?matchId=demo"
            f"&since={initial_seq}"
        )

        print("Connecting clients...")

        connection_results = await asyncio.gather(
            *[
                websockets.connect(
                    uri,
                    open_timeout=60,
                    close_timeout=5,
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

        failures = [
            result
            for result in connection_results
            if isinstance(result, BaseException)
        ]

        for failure in failures[:5]:
            print("Connection error:", repr(failure))

        assert len(connections) == CLIENT_COUNT, (
            f"Only {len(connections)} clients connected"
        )

        print(
            f"Connected clients: "
            f"{len(connections)}/{CLIENT_COUNT}"
        )

        start_seq = await get_latest_sequence()

        print("Measurement starting sequence:", start_seq)
        print("Receiving deliveries...\n")

        receiver_tasks = [
            asyncio.create_task(
                receive_deliveries(
                    client_id=index + 1,
                    websocket=websocket,
                    last_seq=initial_seq,
                    start_seq=start_seq,
                )
            )
            for index, websocket
            in enumerate(connections)
        ]

        results = await asyncio.gather(*receiver_tasks)

        expected_sequences = list(
            range(
                start_seq + 1,
                start_seq + BALL_COUNT + 1,
            )
        )

        all_estimated_latencies = []

        for result in results:
            assert (
                result["sequences"]
                == expected_sequences
            )

            all_estimated_latencies.extend(
                result["estimated_latencies"]
            )

            print(
                f"Client {result['client_id']:02d}: "
                f"{len(result['sequences'])} deliveries | "
                "Sequence verified"
            )

        expected_events = CLIENT_COUNT * BALL_COUNT

        received_events = sum(
            len(result["sequences"])
            for result in results
        )

        broadcast_spreads = []
        first_receipt_times = []

        print("\nPER-DELIVERY BROADCAST SPREAD")

        for seq in expected_sequences:
            receipt_times = [
                result["receipt_times"][seq]
                for result in results
            ]

            spread_ms = (
                max(receipt_times) - min(receipt_times)
            ) * 1000

            broadcast_spreads.append(spread_ms)
            first_receipt_times.append(
                min(receipt_times)
            )

            print(
                f"Sequence {seq}: "
                f"{spread_ms:.2f} ms"
            )

        delivery_intervals = [
            current - previous
            for previous, current in zip(
                first_receipt_times,
                first_receipt_times[1:],
            )
        ]

        within_one_second = sum(
            spread <= 1000
            for spread in broadcast_spreads
        )

        elapsed = time.perf_counter() - started_at

        print("\n" + "=" * 60)
        print("PRODUCTION LOAD TEST RESULTS")
        print("=" * 60)

        print("Connected clients:", len(connections))
        print("Expected event receptions:", expected_events)
        print("Actual event receptions:", received_events)

        print(
            "Delivery success rate: "
            f"{received_events / expected_events * 100:.2f}%"
        )

        print("Missing deliveries: 0")
        print("Duplicate deliveries: 0")
        print("Out-of-order deliveries: 0")

        print(
            "Average broadcast spread: "
            f"{statistics.mean(broadcast_spreads):.2f} ms"
        )

        print(
            "P95 broadcast spread: "
            f"{percentile_95(broadcast_spreads):.2f} ms"
        )

        print(
            "Maximum broadcast spread: "
            f"{max(broadcast_spreads):.2f} ms"
        )

        print(
            "Broadcast spreads within one second: "
            f"{within_one_second}/{BALL_COUNT}"
        )

        print(
            "Average observed delivery interval: "
            f"{statistics.mean(delivery_intervals):.2f}s"
        )

        print(
            "Maximum observed delivery interval: "
            f"{max(delivery_intervals):.2f}s"
        )

        print("\nESTIMATED END-TO-END LATENCY")
        print("Clock-dependent; not independently verified.")

        if all_estimated_latencies:
            print(
                "Average estimated latency: "
                f"{statistics.mean(all_estimated_latencies):.2f} ms"
            )

            print(
                "P95 estimated latency: "
                f"{percentile_95(all_estimated_latencies):.2f} ms"
            )

            print(
                "Maximum estimated latency: "
                f"{max(all_estimated_latencies):.2f} ms"
            )

            print(
                "Negative latency samples:",
                sum(
                    latency < 0
                    for latency in all_estimated_latencies
                ),
            )

        print(f"\nTotal test duration: {elapsed:.2f}s")

        assert received_events == expected_events

        print(
            "\nPASS: All clients received "
            "all deliveries in sequence."
        )

        if within_one_second == BALL_COUNT:
            print(
                "PASS: All broadcast reception spreads "
                "were within one second."
            )
        else:
            print(
                "WARNING: Some broadcast reception "
                "spreads exceeded one second."
            )

        print(
            "NOTE: Reception spread does not establish "
            "absolute server-to-client latency."
        )

    finally:
        for task in receiver_tasks:
            if not task.done():
                task.cancel()

        await asyncio.gather(
            *receiver_tasks,
            return_exceptions=True,
        )

        await asyncio.gather(
            *[
                websocket.close()
                for websocket in connections
            ],
            return_exceptions=True,
        )


if __name__ == "__main__":
    asyncio.run(main())