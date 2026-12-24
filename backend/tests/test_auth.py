import pytest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import create_app
from app.database import Base, get_db
from app.models.user import User
from app.dependencies import require_admin
from app.services.security import (
    hash_password,
    verify_password,
    create_access_token,
    decode_access_token,
)

app = create_app(enable_simulator=False)

@pytest.fixture
def client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    TestingSession = sessionmaker(bind=engine)

    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.pop(get_db, None)
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


FAN = {
    "email": "testfan@example.com",
    "password": "TestPassword123!",
    "name": "Test Fan",
}


def test_signup(client):
    response = client.post("/api/auth/signup", json=FAN)

    assert response.status_code == 201

    data = response.json()

    assert data["token"]
    assert data["user"]["email"] == FAN["email"]
    assert data["user"]["role"] == "fan"
    assert "password_hash" not in data["user"]
    assert "password" not in data["user"]


def test_duplicate_signup(client):
    client.post("/api/auth/signup", json=FAN)

    response = client.post("/api/auth/signup", json=FAN)

    assert response.status_code == 409


def test_short_password(client):
    response = client.post(
        "/api/auth/signup",
        json={**FAN, "password": "123"},
    )

    assert response.status_code == 422


def test_admin_role_injection(client):
    response = client.post(
        "/api/auth/signup",
        json={**FAN, "role": "admin"},
    )

    assert response.status_code == 422


def test_login(client):
    client.post("/api/auth/signup", json=FAN)

    response = client.post(
        "/api/auth/login",
        json={
            "email": FAN["email"],
            "password": FAN["password"],
        },
    )

    assert response.status_code == 200
    assert response.json()["token"]
    assert response.json()["user"]["role"] == "fan"


def test_wrong_password(client):
    client.post("/api/auth/signup", json=FAN)

    response = client.post(
        "/api/auth/login",
        json={
            "email": FAN["email"],
            "password": "WrongPassword",
        },
    )

    assert response.status_code == 401


def test_protected_endpoint(client):
    signup = client.post("/api/auth/signup", json=FAN)
    token = signup.json()["token"]

    response = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json()["email"] == FAN["email"]


def test_missing_token(client):
    response = client.get("/api/auth/me")

    assert response.status_code == 401


def test_invalid_token(client):
    response = client.get(
        "/api/auth/me",
        headers={"Authorization": "Bearer invalid-token"},
    )

    assert response.status_code == 401


def test_password_hashing():
    password = "TestPassword123!"
    hashed = hash_password(password)

    assert hashed != password
    assert verify_password(password, hashed)
    assert not verify_password("wrong", hashed)
    assert hashed != hash_password(password)


def test_jwt():
    token = create_access_token(1)

    assert decode_access_token(token) == 1
    assert decode_access_token("invalid-token") is None


def test_fan_admin_access():
    from fastapi import HTTPException

    fan = User(role="fan")

    with pytest.raises(HTTPException) as error:
        require_admin(fan)

    assert error.value.status_code == 403


def test_admin_access():
    admin = User(role="admin")

    assert require_admin(admin) is admin
