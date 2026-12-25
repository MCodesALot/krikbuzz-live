import asyncio
import json

import httpx
import websockets


async def main():
    base_url = "http://127.0.0.1:8000"

    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.get(
            f"{base_url}/api/matches"
        )
        response.raise_for_status()

        match = next(
            match
            for match in response.json()["matches"]
            if match["id"] == "demo"
        )

        since = match["last_seq"]

        ws_url = (
            "ws://127.0.0.1:8000/ws"
            f"?matchId=demo&since={since}"
        )

        received = []

        print("Connecting to live commentary stream...\n")

        async with websockets.connect(ws_url) as ws:

            async with asyncio.timeout(45):
                while len(received) < 10:
                    event = json.loads(await ws.recv())

                    if event.get("type") != "ball":
                        continue

                    assert event["commentary"], (
                        "Missing commentary"
                    )

                    expected_seq = since + len(received) + 1

                    assert event["seq"] == expected_seq

                    expected_score = (
                        f'{event["total_runs"]}/'
                        f'{event["total_wickets"]}'
                    )

                    assert expected_score in event["commentary"]

                    assert (
                        event["batting_team"]
                        in event["commentary"]
                    )

                    received.append(event)

                    print(
                        f'[PASS] Seq {event["seq"]}: '
                        f'{event["commentary"]}'
                    )

        response = await client.get(
            f"{base_url}/api/matches/demo/balls",
            params={"since": since},
        )

        response.raise_for_status()

        persisted = {
            ball["seq"]: ball
            for ball in response.json()["balls"]
        }

        for event in received:
            assert event["seq"] in persisted

            assert (
                persisted[event["seq"]]["commentary"]
                == event["commentary"]
            )

        print("\n--- Verification summary ---")
        print("Live deliveries received: 10/10")
        print("Commentary present: 10/10")
        print("Correct score and team: 10/10")
        print("Sequential delivery order: PASS")
        print("Database persistence: PASS")
        print("\nAll live commentary checks passed!")


if __name__ == "__main__":
    asyncio.run(main())