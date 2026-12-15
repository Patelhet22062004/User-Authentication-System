from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.user import User


def test_register_hashes_password_and_rejects_duplicate_email(
    client: TestClient,
    db_session: Session,
) -> None:
    payload = {
        "name": "Alice Tan",
        "email": "Alice@Example.com",
        "password": "Password123",
    }
    res = client.post("/api/auth/register", json=payload)
    assert res.status_code == 201
    data = res.json()
    assert data["email"] == "alice@example.com"
    assert "hashed_password" not in data

    user = db_session.scalar(select(User).where(User.email == "alice@example.com"))
    assert user is not None
    assert user.hashed_password != "Password123"
    assert user.hashed_password.startswith("$argon2")

    dup = client.post("/api/auth/register", json={**payload, "email": "alice@example.com"})
    assert dup.status_code == 409


def test_login_me_refresh_and_logout_flow(client: TestClient) -> None:
    client.post(
        "/api/auth/register",
        json={"name": "Bob Lee", "email": "bob@example.com", "password": "Password123"},
    )

    bad_login = client.post(
        "/api/auth/login",
        json={"email": "bob@example.com", "password": "WrongPassword"},
    )
    assert bad_login.status_code == 401

    login_res = client.post(
        "/api/auth/login",
        json={"email": "bob@example.com", "password": "Password123"},
    )
    assert login_res.status_code == 200
    first_refresh = login_res.json()["refresh_token"]

    me_res = client.get("/api/auth/me")
    assert me_res.status_code == 200
    assert me_res.json()["email"] == "bob@example.com"

    refresh_res = client.post("/api/auth/refresh")
    assert refresh_res.status_code == 200
    second_refresh = refresh_res.json()["refresh_token"]
    assert second_refresh != first_refresh

    old_refresh_reuse = client.post(
        "/api/auth/refresh",
        json={"refresh_token": first_refresh},
    )
    assert old_refresh_reuse.status_code == 401

    logout_res = client.post("/api/auth/logout")
    assert logout_res.status_code == 200
    assert client.get("/api/auth/me").status_code == 401

    after_logout_refresh = client.post(
        "/api/auth/refresh",
        json={"refresh_token": second_refresh},
    )
    assert after_logout_refresh.status_code == 401


def test_register_validation_error_returns_422(client: TestClient) -> None:
    res = client.post(
        "/api/auth/register",
        json={"name": "A", "email": "invalid-email", "password": "123"},
    )
    assert res.status_code == 422
    assert res.json()["error"]["code"] == "VALIDATION_ERROR"
