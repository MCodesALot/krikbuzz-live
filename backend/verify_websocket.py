
import asyncio
import json

import httpx
import websockets


async def receive_ball(websocket):

    async with asyncio.timeout(10):

        while True:

            raw_message = await websocket.recv()

            message = json.loads(raw_message)

            if message.get("type") != "ball":
                continue

            return message


async def main():

    async with httpx.AsyncClient() as client:

        response = await client.get(
            "http://127.0.0.1:8000/api/matches"
        )

        response.raise_for_status()

        match = next(
            match
            for match in response.json()["matches"]
            if match["id"] == "demo"
        )

    last_seq = match["last_seq"]

    uri = (
        "ws://127.0.0.1:8000/ws"
        f"?matchId=demo&since={last_seq}"
    )

    print("Starting sequence:", last_seq)
    print("Connecting to WebSocket...")

    async with websockets.connect(uri) as websocket:

        print("WebSocket connected successfully!")

        for _ in range(5):

            ball = await receive_ball(websocket)

            assert ball["seq"] == last_seq + 1, (
                f"Expected {last_seq + 1}, "
                f"received {ball['seq']}"
            )

            last_seq = ball["seq"]

            print(
                f"Seq: {ball['seq']} | "
                f"Team: {ball['batting_team']} | "
                f"Score: {ball['total_runs']}/"
                f"{ball['total_wickets']} | "
                f"Overs: {ball['overs']} | "
                f"Runs: {ball['runs']} | "
                f"Extras: {ball['extras']} | "
                f"Wicket: {ball['is_wicket']}"
            )

    print("\nSUCCESS: Received 5 consecutive deliveries.")


if __name__ == "__main__":
    asyncio.run(main())
