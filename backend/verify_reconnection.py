
import asyncio
import json

import httpx
import websockets


BASE_URL = "http://127.0.0.1:8000"
WS_URL = "ws://127.0.0.1:8000/ws"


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


async def receive_ball(websocket, last_seq):

    async with asyncio.timeout(10):

        while True:

            raw_message = await websocket.recv()

            ball = json.loads(raw_message)

            # Ignore leaderboard, chat and other events.
            if ball.get("type") != "ball":
                continue

            assert ball["seq"] == last_seq + 1, (
                f"Expected {last_seq + 1}, "
                f"received {ball['seq']}"
            )

            return ball


async def main():

    last_seq = await get_latest_sequence()

    print("Initial sequence:", last_seq)

    print("\n--- FIRST CONNECTION ---")

    uri = (
        f"{WS_URL}?matchId=demo&since={last_seq}"
    )

    async with websockets.connect(uri) as websocket:

        for _ in range(3):

            ball = await receive_ball(
                websocket,
                last_seq,
            )

            last_seq = ball["seq"]

            print("Received:", last_seq)

    disconnected_at = last_seq

    print("\nDisconnected at:", disconnected_at)

    print("Simulating connection loss for 12 seconds...")

    await asyncio.sleep(12)

    latest_seq = await get_latest_sequence()

    missed_count = latest_seq - disconnected_at

    print("Latest server sequence:", latest_seq)
    print("Missed deliveries:", missed_count)

    assert missed_count > 0

    print("\n--- RECONNECTION ---")

    uri = (
        f"{WS_URL}?matchId=demo"
        f"&since={disconnected_at}"
    )

    recovered_sequences = []

    async with websockets.connect(uri) as websocket:

        for _ in range(missed_count):

            ball = await receive_ball(
                websocket,
                last_seq,
            )

            last_seq = ball["seq"]

            recovered_sequences.append(last_seq)

            print("Recovered:", last_seq)

        expected_sequences = list(
            range(
                disconnected_at + 1,
                latest_seq + 1,
            )
        )

        assert recovered_sequences == expected_sequences

        print("\nAll missed deliveries recovered.")

        print("\n--- CONTINUED LIVE STREAM ---")

        for _ in range(3):

            ball = await receive_ball(
                websocket,
                last_seq,
            )

            last_seq = ball["seq"]

            print("Live delivery:", last_seq)

    print("\nSUCCESS: Reconnection recovery passed.")
    print("Missed deliveries recovered:", missed_count)
    print("Sequence gaps: 0")
    print("Duplicate deliveries: 0")


if __name__ == "__main__":
    asyncio.run(main())
