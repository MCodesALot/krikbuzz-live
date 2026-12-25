import pytest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import create_app
from app.models.user import User
from app.models.match import Match

from app.services import ask_service
from app.services.security import create_access_token
from app.services.llm_service import LLMServiceError
from app.services.match_service import simulate_ball
from app.services.cricket_engine import DeliveryOutcome


@pytest.fixture
def client(monkeypatch):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    TestingSession = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
    )

    Base.metadata.create_all(bind=engine)

    with TestingSession() as db:
        db.add(
            User(
                id=1,
                name="Test Fan",
                email="test@example.com",
                password_hash="unused",
                role="fan",
            )
        )

        db.add(
            Match(
                id="demo",
                team_a="Bengaluru",
                team_b="Mumbai",
                total_overs=20,
                cycle_id=1,
                innings=1,
                runs=0,
                wickets=0,
                legal_balls=0,
                last_seq=0,
                status="live",
            )
        )

        db.commit()

        simulate_ball(
            db,
            "demo",
            DeliveryOutcome(runs=4),
        )

        simulate_ball(
            db,
            "demo",
            DeliveryOutcome(runs=6),
        )

        simulate_ball(
            db,
            "demo",
            DeliveryOutcome(is_wicket=True),
        )

        simulate_ball(
            db,
            "demo",
            DeliveryOutcome(
                extras=1,
                extra_type="wide",
                is_legal=False,
            ),
        )

    def override_get_db():
        with TestingSession() as db:
            yield db

    app = create_app(enable_simulator=False)

    app.dependency_overrides[get_db] = override_get_db

    ask_service.ask_rate_limiter.reset()

    monkeypatch.setattr(
        ask_service,
        "classify_question",
        lambda question: "current_score",
    )

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
    ask_service.ask_rate_limiter.reset()

    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def auth_headers():
    return {
        "Authorization": (
            f"Bearer {create_access_token(1)}"
        )
    }


def ask(client, question="What is the score?"):
    return client.post(
        "/api/matches/demo/ask",
        json={"question": question},
        headers=auth_headers(),
    )


def test_current_score(client):
    response = ask(client)

    assert response.status_code == 200
    assert "Bengaluru" in response.json()["answer"]
    assert "11/1" in response.json()["answer"]
    assert "0.3 overs" in response.json()["answer"]


@pytest.mark.parametrize(
    "intent, expected",
    [
        ("batting_team", "Bengaluru"),
        ("run_rate", "22.00"),
        ("chase_status", "not been established"),
        ("sixes", "1 sixes"),
        ("fours", "1 fours"),
        ("wickets", "1 wickets"),
        ("last_ball", "11/1"),
        ("last_over", "11 runs"),
        ("leaderboard", "No predictions"),
        ("match_status", "is live"),
    ],
)
def test_grounded_intents(
    client,
    monkeypatch,
    intent,
    expected,
):
    monkeypatch.setattr(
        ask_service,
        "classify_question",
        lambda question: intent,
    )

    response = ask(client)

    assert response.status_code == 200
    assert expected in response.json()["answer"]


def test_unsupported_question(client, monkeypatch):
    monkeypatch.setattr(
        ask_service,
        "classify_question",
        lambda question: "unsupported",
    )

    response = ask(
        client,
        "Who hit the last six?",
    )

    assert response.status_code == 200
    assert (
        response.json()["answer"]
        == ask_service.UNSUPPORTED_ANSWER
    )


def test_missing_authentication(client):
    response = client.post(
        "/api/matches/demo/ask",
        json={"question": "What is the score?"},
    )

    assert response.status_code == 401


def test_invalid_token(client):
    response = client.post(
        "/api/matches/demo/ask",
        json={"question": "What is the score?"},
        headers={
            "Authorization": "Bearer invalid-token"
        },
    )

    assert response.status_code == 401


@pytest.mark.parametrize(
    "question",
    ["", "   ", "x" * 501],
)
def test_invalid_question(client, question):
    response = ask(client, question)

    assert response.status_code == 422


def test_extra_fields_rejected(client):
    response = client.post(
        "/api/matches/demo/ask",
        json={
            "question": "What is the score?",
            "user_id": 99,
        },
        headers=auth_headers(),
    )

    assert response.status_code == 422


def test_unknown_match(client):
    response = client.post(
        "/api/matches/unknown/ask",
        json={"question": "What is the score?"},
        headers=auth_headers(),
    )

    assert response.status_code == 404


def test_rate_limit(client):
    for _ in range(3):
        assert ask(client).status_code == 200

    response = ask(client)

    assert response.status_code == 429
    assert "Retry-After" in response.headers


def test_ai_failure(client, monkeypatch):
    def fail(question):
        raise LLMServiceError("AI unavailable")

    monkeypatch.setattr(
        ask_service,
        "classify_question",
        fail,
    )

    response = ask(client)

    assert response.status_code == 503


@pytest.mark.parametrize(
    "model_output, expected",
    [
        ("current_score", "current_score"),
        ("  RUN_RATE  ", "run_rate"),
        ("unsupported", "unsupported"),
        ("SELECT * FROM users", "unsupported"),
        ("invented_intent", "unsupported"),
    ],
)
def test_intent_validation(
    monkeypatch,
    model_output,
    expected,
):
    monkeypatch.setattr(
        ask_service,
        "generate_text",
        lambda **kwargs: model_output,
    )

    assert (
        ask_service.classify_question("Test question")
        == expected
    )