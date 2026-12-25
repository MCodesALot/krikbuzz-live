
import asyncio
import json

from getpass import getpass

import httpx
import websockets


BASE_URL = "http://127.0.0.1:8000"
WS_URL = "ws://127.0.0.1:8000/ws"


async def receive_ball(websocket):

    async with asyncio.timeout(10):

        while True:

            raw = await websocket.recv()

            message = json.loads(raw)

            if message.get("type") != "ball":
                continue

            return message


async def main():

    password = getpass("Enter admin password: ")

    async with httpx.AsyncClient() as client:

        login = await client.post(
            f"{BASE_URL}/api/auth/login",
            json={
                "email": "admin@example.com",
                "password": password,
            },
        )

        login.raise_for_status()

        auth = login.json()

        assert auth["user"]["role"] == "admin"

        token = auth["token"]

        print("Admin authentication successful.")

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

        uri = (
            f"{WS_URL}?matchId=demo"
            f"&since={last_seq}"
        )

        async with websockets.connect(uri) as websocket:

            print("WebSocket connected.")
            print("Starting sequence:", last_seq)

            simulation = await client.post(
                f"{BASE_URL}/api/matches/demo/simulate",
                headers={
                    "Authorization": f"Bearer {token}"
                },
            )

            simulation.raise_for_status()

            admin_ball = simulation.json()
            target_seq = admin_ball["seq"]

            print("Admin-generated sequence:", target_seq)

            while last_seq < target_seq:

                ball = await receive_ball(websocket)

                assert ball["seq"] == last_seq + 1, (
                    f"Expected {last_seq + 1}, "
                    f"received {ball['seq']}"
                )

                last_seq = ball["seq"]

                print("WebSocket received:", last_seq)

                if last_seq == target_seq:

                    assert "generated_at" in ball

                    event_payload = {
                        key: value
                        for key, value in ball.items()
                        if key != "generated_at"
                    }

                    assert event_payload == admin_ball

                    print(
                        "Admin delivery matches "
                        "WebSocket ball data exactly."
                    )

                    print(
                        "Generation timestamp verified."
                    )

            history = await client.get(
                f"{BASE_URL}/api/matches/demo/balls",
                params={"since": target_seq - 1},
            )

            history.raise_for_status()

            persisted_ball = next(
                ball
                for ball in history.json()["balls"]
                if ball["seq"] == target_seq
            )

            assert persisted_ball == admin_ball

            print("Database persistence verified.")

    print("\nSUCCESS: Admin broadcast test passed.")
    print("Sequence gaps: 0")
    print("Duplicate deliveries: 0")


if __name__ == "__main__":
    asyncio.run(main())
