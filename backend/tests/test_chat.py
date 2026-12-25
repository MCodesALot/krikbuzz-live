
import pytest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import create_app

from app.models.user import User
from app.models.chat_message import ChatMessage

from app.services.match_service import initialize_demo_match
from app.services.security import create_access_token
from app.services.rate_limiter import (
    SlidingWindowRateLimiter,
    chat_rate_limiter,
)
from app.services.llm_service import LLMServiceError

import app.services.chat_service as chat_service
import app.services.moderation_service as moderation_service
import app.services.rate_limiter as rate_limiter


CHAT_URL = "/api/matches/demo/chat"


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
    )

    Base.metadata.create_all(bind=engine)

    with TestingSession() as db:

        initialize_demo_match(db)

        db.add_all([
            User(
                id=1,
                name="Fan One",
                email="fan1@example.com",
                password_hash="unused",
                role="fan",
            ),
            User(
                id=2,
                name="Fan Two",
                email="fan2@example.com",
                password_hash="unused",
                role="fan",
            ),
        ])

        db.commit()

    def override_get_db():

        with TestingSession() as db:
            yield db

    app = create_app(enable_simulator=False)

    app.dependency_overrides[get_db] = override_get_db

    chat_rate_limiter.reset()

    monkeypatch.setattr(
        chat_service,
        "moderate_message",
        lambda text: True,
    )

    try:

        with TestClient(app) as test_client:
            yield test_client

    finally:

        chat_rate_limiter.reset()
        app.dependency_overrides.clear()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


def auth_headers(user_id=1):

    return {
        "Authorization": (
            f"Bearer {create_access_token(user_id)}"
        )
    }


def send_message(
    client,
    text="Great shot!",
    user_id=1,
):

    return client.post(
        CHAT_URL,
        json={"text": text},
        headers=auth_headers(user_id),
    )


def test_send_approved_message(client):

    response = send_message(client)

    assert response.status_code == 201

    data = response.json()

    assert data["type"] == "chat"
    assert data["match_id"] == "demo"
    assert data["user_id"] == 1
    assert data["name"] == "Fan One"
    assert data["text"] == "Great shot!"
    assert data["id"] > 0
    assert data["created_at"]


def test_message_persisted(client):

    response = send_message(client)

    history = client.get(CHAT_URL)

    assert history.status_code == 200
    assert history.json()["messages"] == [
        response.json()
    ]


def test_missing_authentication(client):

    response = client.post(
        CHAT_URL,
        json={"text": "Great shot!"},
    )

    assert response.status_code == 401


def test_invalid_token(client):

    response = client.post(
        CHAT_URL,
        json={"text": "Great shot!"},
        headers={
            "Authorization": "Bearer invalid-token"
        },
    )

    assert response.status_code == 401


@pytest.mark.parametrize(
    "text",
    ["", "   ", "x" * 501],
)
def test_invalid_message(client, text):

    response = send_message(client, text)

    assert response.status_code == 422


def test_message_whitespace_trimmed(client):

    response = send_message(
        client,
        "  Great shot!  ",
    )

    assert response.status_code == 201
    assert response.json()["text"] == "Great shot!"


def test_sender_identity_cannot_be_spoofed(client):

    response = client.post(
        CHAT_URL,
        json={
            "text": "Great shot!",
            "user_id": 2,
            "name": "Another user",
        },
        headers=auth_headers(),
    )

    assert response.status_code == 422


def test_unknown_match(client):

    response = client.post(
        "/api/matches/unknown/chat",
        json={"text": "Great shot!"},
        headers=auth_headers(),
    )

    assert response.status_code == 404


def test_abusive_message_rejected(
    client,
    monkeypatch,
):

    monkeypatch.setattr(
        chat_service,
        "moderate_message",
        lambda text: False,
    )

    response = send_message(
        client,
        "Abusive message",
    )

    assert response.status_code == 422

    history = client.get(CHAT_URL)

    assert history.json()["messages"] == []


def test_moderation_failure_is_fail_closed(
    client,
    monkeypatch,
):

    def unavailable(text):

        raise LLMServiceError(
            "AI unavailable"
        )

    monkeypatch.setattr(
        chat_service,
        "moderate_message",
        unavailable,
    )

    response = send_message(client)

    assert response.status_code == 503

    history = client.get(CHAT_URL)

    assert history.json()["messages"] == []


def test_rate_limit(client):

    for _ in range(5):

        response = send_message(client)

        assert response.status_code == 201

    response = send_message(client)

    assert response.status_code == 429
    assert int(response.headers["Retry-After"]) > 0

    history = client.get(CHAT_URL)

    assert len(history.json()["messages"]) == 5


def test_rate_limit_before_moderation(
    client,
    monkeypatch,
):

    calls = []

    def moderate(text):

        calls.append(text)

        return True

    monkeypatch.setattr(
        chat_service,
        "moderate_message",
        moderate,
    )

    for _ in range(6):
        send_message(client)

    assert len(calls) == 5


def test_rejected_attempts_consume_rate_limit(
    client,
    monkeypatch,
):

    monkeypatch.setattr(
        chat_service,
        "moderate_message",
        lambda text: False,
    )

    for _ in range(5):

        response = send_message(client)

        assert response.status_code == 422

    response = send_message(client)

    assert response.status_code == 429


def test_independent_user_rate_limits(client):

    for _ in range(5):

        assert send_message(
            client,
            user_id=1,
        ).status_code == 201

    assert send_message(
        client,
        user_id=1,
    ).status_code == 429

    assert send_message(
        client,
        user_id=2,
    ).status_code == 201


def test_empty_chat_history(client):

    response = client.get(CHAT_URL)

    assert response.status_code == 200
    assert response.json()["messages"] == []


def test_chat_history_order(client):

    for text in ["First", "Second", "Third"]:

        assert send_message(
            client,
            text,
        ).status_code == 201

    messages = client.get(
        CHAT_URL
    ).json()["messages"]

    assert [
        message["text"]
        for message in messages
    ] == ["First", "Second", "Third"]


def test_chat_history_limit(client):

    for text in ["First", "Second", "Third"]:
        send_message(client, text)

    messages = client.get(
        CHAT_URL,
        params={"limit": 2},
    ).json()["messages"]

    assert [
        message["text"]
        for message in messages
    ] == ["Second", "Third"]


def test_chat_history_after_id(client):

    first = send_message(
        client,
        "First",
    ).json()

    send_message(client, "Second")
    send_message(client, "Third")

    messages = client.get(
        CHAT_URL,
        params={"after_id": first["id"]},
    ).json()["messages"]

    assert [
        message["text"]
        for message in messages
    ] == ["Second", "Third"]


def test_unknown_match_history(client):

    response = client.get(
        "/api/matches/unknown/chat"
    )

    assert response.status_code == 404


def test_invalid_history_parameters(client):

    assert client.get(
        CHAT_URL,
        params={"limit": 101},
    ).status_code == 422

    assert client.get(
        CHAT_URL,
        params={"after_id": -1},
    ).status_code == 422


def test_rate_limit_window_expiration(monkeypatch):

    clock = [100.0]

    monkeypatch.setattr(
        rate_limiter.time,
        "monotonic",
        lambda: clock[0],
    )

    limiter = SlidingWindowRateLimiter()

    for _ in range(5):

        assert limiter.allow(1) == (True, 0)

    assert limiter.allow(1) == (False, 10)

    clock[0] = 109.0

    assert limiter.allow(1) == (False, 1)

    clock[0] = 110.0

    assert limiter.allow(1) == (True, 0)


@pytest.mark.parametrize(
    "decision,expected",
    [
        ("ALLOW", True),
        ("BLOCK", False),
        (" allow ", True),
    ],
)
def test_moderation_response_parsing(
    monkeypatch,
    decision,
    expected,
):

    monkeypatch.setattr(
        moderation_service,
        "generate_text",
        lambda **kwargs: decision,
    )

    assert (
        moderation_service.moderate_message(
            "Test message"
        )
        is expected
    )


def test_invalid_moderation_response(monkeypatch):

    monkeypatch.setattr(
        moderation_service,
        "generate_text",
        lambda **kwargs: "Unexpected response",
    )

    with pytest.raises(LLMServiceError):

        moderation_service.moderate_message(
            "Test message"
        )
