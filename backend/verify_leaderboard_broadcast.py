import asyncio
import json

import httpx
import websockets


BASE_URL = "http://127.0.0.1:8000"


async def main():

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

        last_seq = match["last_seq"]

        print("Starting sequence:", last_seq)

        ws_url = (
            "ws://127.0.0.1:8000/ws"
            f"?matchId=demo&since={last_seq}"
        )

        ball_count = 0
        leaderboard_count = 0

        async with websockets.connect(ws_url) as ws:

            async with asyncio.timeout(90):

                while (
                    ball_count < 5
                    or leaderboard_count < 1
                ):

                    message = json.loads(
                        await ws.recv()
                    )

                    if message["type"] == "ball":

                        seq = message["seq"]

                        assert seq == last_seq + 1, (
                            "Ball sequence gap detected"
                        )

                        last_seq = seq
                        ball_count += 1

                        print("Ball received:", seq)

                    elif message["type"] == "leaderboard":

                        assert message["match_id"] == "demo"
                        assert message["action"] == "refresh"

                        leaderboard_count += 1

                        print(
                            "Leaderboard notification:",
                            message,
                        )

                        response = await client.get(
                            f"{BASE_URL}/api/matches/demo/leaderboard"
                        )

                        response.raise_for_status()

                        print(
                            "Leaderboard API:",
                            response.json(),
                        )

        print("\nVerification successful")
        print("Ball events:", ball_count)
        print("Leaderboard events:", leaderboard_count)
        print("No ball sequence gaps detected")


if __name__ == "__main__":
    asyncio.run(main())