import pytest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import create_app
from app.models import User, Match, Prediction
from app.services.security import create_access_token

from app.services.match_service import (
    initialize_demo_match,
    simulate_ball,
)

from app.services.cricket_engine import DeliveryOutcome

from app.services.prediction_service import (
    calculate_prediction_points,
)


PREDICTION_URL = "/api/matches/demo/predictions"
LEADERBOARD_URL = "/api/matches/demo/leaderboard"


@pytest.fixture
def setup():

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

    app = create_app(enable_simulator=False)

    def override_get_db():

        with TestingSession() as db:
            yield db

    app.dependency_overrides[get_db] = override_get_db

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
            User(
                id=3,
                name="Admin",
                email="admin@example.com",
                password_hash="unused",
                role="admin",
            ),
        ])

        db.commit()

    try:

        with TestClient(app) as client:
            yield client, TestingSession

    finally:

        app.dependency_overrides.clear()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


def auth_headers(user_id=1):

    return {
        "Authorization":
            f"Bearer {create_access_token(user_id)}"
    }


def predict(
    client,
    user_id=1,
    innings=1,
    over=1,
    bucket="6-10",
):

    return client.post(
        PREDICTION_URL,
        headers=auth_headers(user_id),
        json={
            "innings": innings,
            "over": over,
            "bucket": bucket,
        },
    )


def test_submit_prediction(setup):

    client, _ = setup

    response = predict(client)

    assert response.status_code == 201

    data = response.json()

    assert data["user_id"] == 1
    assert data["cycle_id"] == 1
    assert data["status"] == "pending"
    assert data["points"] == 0


def test_duplicate_prediction(setup):

    client, _ = setup

    assert predict(client).status_code == 201
    assert predict(client).status_code == 409


def test_prediction_requires_auth(setup):

    client, _ = setup

    response = client.post(
        PREDICTION_URL,
        json={
            "innings": 1,
            "over": 1,
            "bucket": "6-10",
        },
    )

    assert response.status_code == 401


def test_admin_cannot_predict(setup):

    client, _ = setup

    assert predict(
        client,
        user_id=3,
    ).status_code == 403


def test_invalid_bucket(setup):

    client, _ = setup

    assert predict(
        client,
        bucket="20+",
    ).status_code == 422


def test_wrong_innings(setup):

    client, _ = setup

    assert predict(
        client,
        innings=2,
    ).status_code == 409


def test_future_over_rejected(setup):

    client, _ = setup

    assert predict(
        client,
        over=5,
    ).status_code == 409


def test_unknown_match(setup):

    client, _ = setup

    response = client.post(
        "/api/matches/unknown/predictions",
        headers=auth_headers(),
        json={
            "innings": 1,
            "over": 1,
            "bucket": "6-10",
        },
    )

    assert response.status_code == 404


def test_prediction_locked_after_first_ball(setup):

    client, Session = setup

    with Session() as db:

        simulate_ball(
            db,
            outcome=DeliveryOutcome(runs=1),
        )

    assert predict(
        client,
        over=1,
    ).status_code == 409

    assert predict(
        client,
        over=2,
    ).status_code == 201


def test_wide_locks_prediction(setup):

    client, Session = setup

    with Session() as db:

        simulate_ball(
            db,
            outcome=DeliveryOutcome(
                extras=1,
                extra_type="wide",
                is_legal=False,
            ),
        )

    assert predict(
        client,
        over=1,
    ).status_code == 409

    assert predict(
        client,
        over=2,
    ).status_code == 201


@pytest.mark.parametrize(
    "bucket,runs,expected",
    [
        ("0-5", 0, 10),
        ("0-5", 5, 10),
        ("6-10", 6, 10),
        ("6-10", 10, 10),
        ("11+", 11, 10),
        ("0-5", 8, 3),
        ("11+", 8, 3),
        ("6-10", 15, 3),
        ("0-5", 15, 0),
        ("11+", 2, 0),
    ],
)
def test_prediction_scoring(
    bucket,
    runs,
    expected,
):

    assert calculate_prediction_points(
        bucket,
        runs,
    ) == expected


def test_empty_leaderboard(setup):

    client, _ = setup

    response = client.get(LEADERBOARD_URL)

    assert response.status_code == 200
    assert response.json()["leaderboard"] == []


def test_pending_prediction_excluded(setup):

    client, _ = setup

    assert predict(client).status_code == 201

    response = client.get(LEADERBOARD_URL)

    assert response.json()["leaderboard"] == []


def test_automatic_settlement_and_ranking(setup):

    client, Session = setup

    assert predict(
        client,
        user_id=1,
        bucket="6-10",
    ).status_code == 201

    assert predict(
        client,
        user_id=2,
        bucket="0-5",
    ).status_code == 201

    with Session() as db:

        for runs in [1, 0, 4, 1, 0, 2]:

            simulate_ball(
                db,
                outcome=DeliveryOutcome(runs=runs),
            )

        predictions = db.scalars(
            select(Prediction)
            .order_by(Prediction.user_id)
        ).all()

        assert predictions[0].status == "settled"
        assert predictions[0].actual_runs == 8
        assert predictions[0].points == 10

        assert predictions[1].status == "settled"
        assert predictions[1].actual_runs == 8
        assert predictions[1].points == 3

    response = client.get(LEADERBOARD_URL)

    assert response.status_code == 200

    leaderboard = response.json()["leaderboard"]

    assert len(leaderboard) == 2

    assert leaderboard[0]["user_id"] == 1
    assert leaderboard[0]["rank"] == 1
    assert leaderboard[0]["points"] == 10

    assert leaderboard[1]["user_id"] == 2
    assert leaderboard[1]["rank"] == 2
    assert leaderboard[1]["points"] == 3


def test_extras_included_in_settlement(setup):

    client, Session = setup

    assert predict(
        client,
        bucket="6-10",
    ).status_code == 201

    with Session() as db:

        simulate_ball(
            db,
            outcome=DeliveryOutcome(
                extras=1,
                extra_type="wide",
                is_legal=False,
            ),
        )

        for runs in [1, 1, 1, 1, 1, 0]:

            simulate_ball(
                db,
                outcome=DeliveryOutcome(runs=runs),
            )

        prediction = db.scalar(select(Prediction))

        assert prediction.actual_runs == 6
        assert prediction.points == 10
        assert prediction.status == "settled"


def test_partial_over_and_void_prediction(setup):

    client, Session = setup

    with Session() as db:

        match = db.get(Match, "demo")
        match.wickets = 9
        db.commit()

    assert predict(
        client,
        over=1,
        bucket="0-5",
    ).status_code == 201

    with Session() as db:

        simulate_ball(
            db,
            outcome=DeliveryOutcome(runs=1),
        )

    assert predict(
        client,
        over=2,
        bucket="6-10",
    ).status_code == 201

    with Session() as db:

        simulate_ball(
            db,
            outcome=DeliveryOutcome(is_wicket=True),
        )

        predictions = db.scalars(
            select(Prediction)
            .order_by(Prediction.over)
        ).all()

        assert predictions[0].status == "settled"
        assert predictions[0].actual_runs == 1
        assert predictions[0].points == 10

        assert predictions[1].status == "void"
        assert predictions[1].points == 0
        assert predictions[1].actual_runs is None

        match = db.get(Match, "demo")

        assert match.innings == 2


def test_predictions_allowed_in_new_cycle(setup):

    client, Session = setup

    assert predict(client).status_code == 201

    with Session() as db:

        match = db.get(Match, "demo")
        match.cycle_id = 2
        db.commit()

    response = predict(client)

    assert response.status_code == 201
    assert response.json()["cycle_id"] == 2