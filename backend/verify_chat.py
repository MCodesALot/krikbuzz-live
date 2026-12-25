
import asyncio
import json
import time
from uuid import uuid4
from getpass import getpass

import httpx
import websockets


BASE_URL = "http://127.0.0.1:8000"
CHAT_URL = "/api/matches/demo/chat"


async def main():

    async with httpx.AsyncClient(
        base_url=BASE_URL,
        timeout=30.0,
    ) as client:

        # 1. Authenticate as a fan

        email = input(
            "Fan email [fan@example.com]: "
        ).strip() or "fan@example.com"

        password = getpass("Fan password: ")

        login = await client.post(
            "/api/auth/login",
            json={
                "email": email,
                "password": password,
            },
        )

        assert login.status_code == 200, login.text

        auth = login.json()

        headers = {
            "Authorization": f"Bearer {auth['token']}"
        }

        print("\nPASS: Fan authentication")

        # 2. Retrieve the current sequence

        response = await client.get("/api/matches")
        response.raise_for_status()

        match = next(
            m for m in response.json()["matches"]
            if m["id"] == "demo"
        )

        seq = match["last_seq"]

        ws_url = (
            "ws://127.0.0.1:8000/ws"
            f"?matchId=demo&since={seq}"
        )

        # 3. Connect two independent fans

        async with (
            websockets.connect(ws_url) as ws1,
            websockets.connect(ws_url) as ws2,
        ):

            print("PASS: Two WebSocket clients connected")

            text = (
                "Brilliant cricket! Great match today. "
                f"Test {uuid4().hex[:8]}"
            )

            start = time.monotonic()

            response = await client.post(
                CHAT_URL,
                json={"text": text},
                headers=headers,
            )

            assert response.status_code == 201, (
                response.status_code,
                response.text,
            )

            message = response.json()

            print("PASS: Gemini approved safe message")
            print("Message ID:", message["id"])

            # 4. Verify both clients receive the message

            async def receive_chat(socket):

                async with asyncio.timeout(20):

                    while True:

                        event = json.loads(
                            await socket.recv()
                        )

                        if (
                            event.get("type") == "chat"
                            and event.get("id") == message["id"]
                        ):
                            return event

            event1, event2 = await asyncio.gather(
                receive_chat(ws1),
                receive_chat(ws2),
            )

            assert event1 == message
            assert event2 == message

            elapsed = time.monotonic() - start

            print("PASS: Both clients received chat event")
            print(
                f"End-to-end response time: {elapsed:.2f}s"
            )

            # 5. Verify PostgreSQL persistence

            history = await client.get(
                CHAT_URL,
                params={"limit": 100},
            )

            assert history.status_code == 200

            assert any(
                item == message
                for item in history.json()["messages"]
            )

            print("PASS: Message persisted in PostgreSQL")

            # 6. Verify abusive message rejection

            abusive_text = (
                "You are a worthless idiot "
                "and everyone should attack you."
            )

            rejected = await client.post(
                CHAT_URL,
                json={"text": abusive_text},
                headers=headers,
            )

            assert rejected.status_code == 422, (
                rejected.status_code,
                rejected.text,
            )

            print("PASS: Abusive message rejected (422)")

            history = await client.get(
                CHAT_URL,
                params={"after_id": message["id"]},
            )

            history.raise_for_status()

            assert not any(
                item["text"] == abusive_text
                for item in history.json()["messages"]
            )

            print("PASS: Rejected message not persisted")

            # 7. Verify unauthenticated requests

            unauthorized = await client.post(
                CHAT_URL,
                json={"text": "Great match!"},
            )

            assert unauthorized.status_code == 401

            print("PASS: Unauthenticated request blocked")

        # 8. Verify history after disconnection

        history = await client.get(
            CHAT_URL,
            params={"after_id": message["id"] - 1},
        )

        history.raise_for_status()

        assert any(
            item["id"] == message["id"]
            for item in history.json()["messages"]
        )

        print("PASS: Chat history recovery")

        print("\nALL LIVE CHAT CHECKS PASSED")


if __name__ == "__main__":
    asyncio.run(main())
