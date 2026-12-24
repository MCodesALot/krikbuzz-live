import pytest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import create_app
from app.database import Base, get_db
from app.models import User
from app.services.match_service import (
    initialize_demo_match,
    simulate_ball,
)
from app.services.cricket_engine import DeliveryOutcome
from app.services.security import create_access_token


@pytest.fixture
def client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    TestingSession = sessionmaker(bind=engine)
    Base.metadata.create_all(bind=engine)

    app = create_app(enable_simulator=False)

    def override_get_db():
        with TestingSession() as db:
            yield db

    app.dependency_overrides[get_db] = override_get_db

    with TestingSession() as db:
        initialize_demo_match(db)

        simulate_ball(db, outcome=DeliveryOutcome(runs=4))

        simulate_ball(
            db,
            outcome=DeliveryOutcome(
                extras=1,
                extra_type="wide",
                is_legal=False,
            ),
        )

        simulate_ball(
            db,
            outcome=DeliveryOutcome(is_wicket=True),
        )

        db.add_all([
            User(
                name="Test Fan",
                email="fan@example.com",
                password_hash="unused",
                role="fan",
            ),
            User(
                name="Test Admin",
                email="admin@example.com",
                password_hash="unused",
                role="admin",
            ),
        ])

        db.commit()

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


def test_get_matches(client):
    response = client.get("/api/matches")

    assert response.status_code == 200

    match = response.json()["matches"][0]

    assert match["id"] == "demo"
    assert match["runs"] == 5
    assert match["wickets"] == 1
    assert match["overs"] == "0.2"
    assert match["run_rate"] == 15.0
    assert match["last_seq"] == 3


def test_get_all_balls(client):
    response = client.get(
        "/api/matches/demo/balls?since=0"
    )

    assert response.status_code == 200

    balls = response.json()["balls"]

    assert len(balls) == 3
    assert [b["seq"] for b in balls] == [1, 2, 3]
    assert all(b["type"] == "ball" for b in balls)


def test_ball_history_since(client):
    response = client.get(
        "/api/matches/demo/balls?since=1"
    )

    assert response.status_code == 200

    balls = response.json()["balls"]

    assert [b["seq"] for b in balls] == [2, 3]


def test_future_sequence(client):
    response = client.get(
        "/api/matches/demo/balls?since=100"
    )

    assert response.status_code == 200
    assert response.json() == {"balls": []}


@pytest.mark.parametrize("since", ["-1", "abc"])
def test_invalid_sequence(client, since):
    response = client.get(
        f"/api/matches/demo/balls?since={since}"
    )

    assert response.status_code == 422


def test_unknown_match(client):
    response = client.get(
        "/api/matches/unknown/balls"
    )

    assert response.status_code == 404


def test_simulate_without_token(client):
    response = client.post(
        "/api/matches/demo/simulate"
    )

    assert response.status_code == 401


def test_fan_cannot_simulate(client):
    token = create_access_token(1)

    response = client.post(
        "/api/matches/demo/simulate",
        headers={
            "Authorization": f"Bearer {token}"
        },
    )

    assert response.status_code == 403


def test_admin_can_simulate(client):
    token = create_access_token(2)

    response = client.post(
        "/api/matches/demo/simulate",
        headers={
            "Authorization": f"Bearer {token}"
        },
    )

    assert response.status_code == 200

    ball = response.json()

    assert ball["seq"] == 4
    assert ball["match_id"] == "demo"

    history = client.get(
        "/api/matches/demo/balls?since=3"
    )

    assert history.status_code == 200
    assert history.json()["balls"] == [ball]


def test_admin_simulate_unknown_match(client):
    token = create_access_token(2)

    response = client.post(
        "/api/matches/unknown/simulate",
        headers={
            "Authorization": f"Bearer {token}"
        },
    )

    assert response.status_code == 404