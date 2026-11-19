"""Login, sessions, rate limiting, route protection and cross-site write blocking."""

import re
from datetime import UTC, datetime, timedelta

import pytest
from argon2 import PasswordHasher
from fastapi.testclient import TestClient
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app import deps
from app.auth import service
from app.config import Settings
from app.deps import SESSION_COOKIE
from app.main import app
from app.models import LoginAttempt, User, UserSession

EMAIL = "login-owner@example.com"
PASSWORD = "correct horse battery staple"  # noqa: S105 (test fixture)
PUBLIC_ROUTES = {
    ("GET", "/api/health"),
    ("POST", "/api/auth/login"),
    ("POST", "/api/auth/logout"),
}


@pytest.fixture
def account(db: Session) -> User:
    return service.set_password(db, EMAIL, PASSWORD)


def log_in(client: TestClient, password: str = PASSWORD, email: str = EMAIL) -> int:
    return client.post("/api/auth/login", json={"email": email, "password": password}).status_code


# Route protection


def test_every_route_requires_login_except_public_ones(anon_client: TestClient) -> None:
    checked = 0
    for route_path, operations in app.openapi()["paths"].items():
        for method in operations:
            method = method.upper()
            if (method, route_path) in PUBLIC_ROUTES:
                continue
            path = re.sub(r"\{[^}]+\}", "1", route_path)
            response = anon_client.request(method, path, json={})
            assert response.status_code == 401, f"{method} {route_path} is not protected"
            checked += 1
    assert checked >= 23  # guard: the loop really exercised the routes (23 as of M3)


# Login and sessions


def test_login_sets_http_only_cookie_and_me_works(anon_client: TestClient, account: User) -> None:
    response = anon_client.post("/api/auth/login", json={"email": EMAIL, "password": PASSWORD})
    assert response.status_code == 200
    assert response.json()["email"] == EMAIL
    cookie = response.headers["set-cookie"]
    assert "HttpOnly" in cookie and "SameSite=lax" in cookie
    assert anon_client.get("/api/auth/me").json()["id"] == account.id
    assert anon_client.get("/api/departments").status_code == 200


def test_email_is_case_insensitive(anon_client: TestClient, account: User) -> None:
    assert log_in(anon_client, email="  Login-Owner@Example.COM ") == 200


def test_only_a_hash_of_the_token_is_stored(
    anon_client: TestClient, account: User, db: Session
) -> None:
    log_in(anon_client)
    token = anon_client.cookies[SESSION_COOKIE]
    stored = db.scalars(select(UserSession.token_hash)).all()
    assert token not in stored and len(stored) == 1


def test_logout_ends_the_session(anon_client: TestClient, account: User) -> None:
    log_in(anon_client)
    token = anon_client.cookies[SESSION_COOKIE]
    assert anon_client.post("/api/auth/logout").status_code == 204
    anon_client.cookies.set(SESSION_COOKIE, token)  # replaying the old cookie must not work
    assert anon_client.get("/api/auth/me").status_code == 401


def test_expired_session_rejected(anon_client: TestClient, account: User, db: Session) -> None:
    log_in(anon_client)
    db.execute(update(UserSession).values(expires_at=datetime.now(UTC) - timedelta(seconds=1)))
    assert anon_client.get("/api/auth/me").status_code == 401


def test_forged_cookie_rejected(anon_client: TestClient, account: User) -> None:
    anon_client.cookies.set(SESSION_COOKIE, "not-a-real-token")
    assert anon_client.get("/api/auth/me").status_code == 401


def test_resetting_password_logs_out_everywhere(
    anon_client: TestClient, account: User, db: Session
) -> None:
    log_in(anon_client)
    service.set_password(db, EMAIL, "a brand new long password")
    assert anon_client.get("/api/auth/me").status_code == 401
    assert log_in(anon_client) == 401
    assert log_in(anon_client, "a brand new long password") == 200


# Failures and rate limiting


def test_wrong_password_and_unknown_email_look_identical(
    anon_client: TestClient, account: User
) -> None:
    wrong = anon_client.post("/api/auth/login", json={"email": EMAIL, "password": "nope"})
    unknown = anon_client.post(
        "/api/auth/login", json={"email": "nobody@example.com", "password": "nope"}
    )
    assert (wrong.status_code, wrong.json()) == (unknown.status_code, unknown.json())
    assert wrong.status_code == 401


def test_account_without_password_cannot_log_in(anon_client: TestClient, db: Session) -> None:
    db.add(User(email="imported@example.com"))  # e.g. created by the legacy importer
    db.flush()
    assert log_in(anon_client, "", "imported@example.com") == 422
    assert log_in(anon_client, "anything at all", "imported@example.com") == 401


def test_five_failures_lock_that_address_even_for_the_right_password(
    anon_client: TestClient, account: User
) -> None:
    for _ in range(service.MAX_FAILURES_PER_EMAIL_AND_IP):
        assert log_in(anon_client, "wrong") == 401
    assert log_in(anon_client) == 429


@pytest.fixture
def behind_proxy(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(deps, "get_settings", lambda: Settings(trust_proxy_headers=True))


def login_from(client: TestClient, ip: str, password: str = PASSWORD) -> int:
    body = {"email": EMAIL, "password": password}
    return client.post("/api/auth/login", json=body, headers={"x-forwarded-for": ip}).status_code


def test_stranger_cannot_lock_owner_out(
    anon_client: TestClient, account: User, behind_proxy: None
) -> None:
    for _ in range(service.MAX_FAILURES_PER_IP):
        login_from(anon_client, "203.0.113.9", "wrong")
    assert login_from(anon_client, "203.0.113.9") == 429  # the attacker's address is blocked
    assert login_from(anon_client, "198.51.100.7") == 200  # the owner's device is not


def test_forwarded_header_ignored_unless_trusted(anon_client: TestClient, account: User) -> None:
    for i in range(service.MAX_FAILURES_PER_EMAIL_AND_IP):
        login_from(anon_client, f"203.0.113.{i}", "wrong")  # rotating fake addresses
    assert login_from(anon_client, "203.0.113.200") == 429  # all counted as one real address


def test_unknown_email_still_runs_password_check(
    anon_client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[str] = []
    original = PasswordHasher.verify

    def spy(self: PasswordHasher, hash: str, password: str) -> bool:
        calls.append(hash)
        return original(self, hash, password)

    monkeypatch.setattr(PasswordHasher, "verify", spy)
    log_in(anon_client, "whatever", "nobody-here@example.com")
    assert len(calls) == 1  # same argon2 work as a real account: no timing leak


def test_old_failed_attempts_are_pruned(anon_client: TestClient, db: Session) -> None:
    old = datetime.now(UTC) - service.RATE_WINDOW - timedelta(minutes=1)
    db.add(LoginAttempt(email="x@example.com", ip_address="1.2.3.4", created_at=old))
    db.flush()
    log_in(anon_client, "whatever", "nobody-here@example.com")
    assert (
        db.scalar(
            select(func.count()).select_from(LoginAttempt).where(LoginAttempt.created_at == old)
        )
        == 0
    )


def test_last_seen_not_rewritten_on_every_request(
    anon_client: TestClient, account: User, db: Session
) -> None:
    log_in(anon_client)
    first = db.scalars(select(UserSession.last_seen_at)).one()
    anon_client.get("/api/auth/me")
    db.expire_all()
    assert db.scalars(select(UserSession.last_seen_at)).one() == first


def test_successful_login_clears_earlier_failures(anon_client: TestClient, account: User) -> None:
    for _ in range(service.MAX_FAILURES_PER_EMAIL_AND_IP - 1):
        log_in(anon_client, "wrong")
    assert log_in(anon_client) == 200
    assert log_in(anon_client, "wrong") == 401  # counter restarted, not locked


def test_short_passwords_refused(db: Session) -> None:
    with pytest.raises(ValueError, match="at least 12"):
        service.set_password(db, EMAIL, "short")


# Cross-site request blocking


def test_cross_site_writes_blocked(client: TestClient) -> None:
    evil = {"origin": "https://evil.example.com"}
    assert client.post("/api/memories", json={"title": "x"}, headers=evil).status_code == 403
    assert client.get("/api/memories", headers=evil).status_code == 200  # reads are harmless


@pytest.mark.parametrize("origin", ["http://testserver", "http://localhost:3000", None])
def test_same_site_and_dev_origins_allowed(client: TestClient, origin: str | None) -> None:
    headers = {"origin": origin} if origin else {}
    response = client.post("/api/memories", json={"title": "x"}, headers=headers)
    assert response.status_code == 201
