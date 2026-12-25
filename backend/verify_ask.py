import time
from getpass import getpass

import httpx


BASE_URL = "http://127.0.0.1:8000"


def main():
    email = input(
        "Fan email [fan@example.com]: "
    ).strip() or "fan@example.com"

    password = getpass("Fan password: ")

    with httpx.Client(
        base_url=BASE_URL,
        timeout=30,
    ) as client:

        login = client.post(
            "/api/auth/login",
            json={
                "email": email,
                "password": password,
            },
        )

        login.raise_for_status()

        token = login.json()["token"]

        headers = {
            "Authorization": f"Bearer {token}"
        }

        print("\n[PASS] Authentication successful")

        questions = [
            (
                "What is the current score?",
                "score",
            ),
            (
                "How many sixes have been hit "
                "in the current match?",
                "sixes",
            ),
            (
                "Which player hit the last six?",
                "unsupported",
            ),
        ]

        timings = []

        for question, category in questions:
            start = time.perf_counter()

            response = client.post(
                "/api/matches/demo/ask",
                json={"question": question},
                headers=headers,
            )

            elapsed = time.perf_counter() - start

            response.raise_for_status()

            answer = response.json()["answer"]

            assert answer.strip()

            if category == "score":
                assert "/" in answer
                assert "overs" in answer.lower()

            elif category == "sixes":
                assert "sixes" in answer.lower()
                assert any(
                    char.isdigit()
                    for char in answer
                )

            elif category == "unsupported":
                assert (
                    "available match data"
                    in answer.lower()
                )

            timings.append(elapsed)

            print(f"\nQuestion: {question}")
            print(f"Answer: {answer}")
            print(f"Response time: {elapsed:.2f}s")
            print("[PASS]")

        # Fourth question should exceed the rate limit.
        limited = client.post(
            "/api/matches/demo/ask",
            json={
                "question": "Who is batting?"
            },
            headers=headers,
        )

        assert limited.status_code == 429
        assert "Retry-After" in limited.headers

        print("\n[PASS] Rate limit enforced")

        # Unauthenticated requests must be rejected.
        unauthorized = client.post(
            "/api/matches/demo/ask",
            json={
                "question": "What is the score?"
            },
        )

        assert unauthorized.status_code == 401

        print("[PASS] Authentication enforced")

        print("\n--- Verification summary ---")
        print("Live Gemini questions: 3/3")
        print("Supported questions: PASS")
        print("Unsupported question refusal: PASS")
        print("Rate limiting: PASS")
        print("Authentication: PASS")

        average = sum(timings) / len(timings)

        print(
            f"Average response time: {average:.2f}s"
        )

        print("\nAll live Q&A checks passed!")


if __name__ == "__main__":
    main()