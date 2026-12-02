"""M8 connectors. Nothing here contacts a real service: email uses the in-memory fake or a
patched smtplib, files go to a temporary folder. The lock under test is the approval engine."""

import threading
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import update
from sqlalchemy.orm import Session

from app.approvals import engine
from app.config import get_settings
from app.connectors import mail
from app.models import Approval, AuditLog, User

EMAIL = {
    "action_type": "email.send",
    "payload": {"to": ["Friend@Example.com"], "subject": "Hello", "body": "Meet at 5pm."},
}


@pytest.fixture(autouse=True)
def clean_settings(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    for name in ("CONNECTOR_EMAIL", "EXPORT_DIR", "SMTP_HOST", "SMTP_FROM"):
        monkeypatch.delenv(f"MYSOUL_{name}", raising=False)
    get_settings.cache_clear()
    mail.FAKE.sent.clear()
    mail.FAKE.ids.clear()
    yield
    get_settings.cache_clear()


def configure(monkeypatch: pytest.MonkeyPatch, **values: str) -> None:
    for name, value in values.items():
        monkeypatch.setenv(f"MYSOUL_{name.upper()}", value)
    get_settings.cache_clear()


def propose(client: TestClient, body: dict[str, Any]) -> dict[str, Any]:
    response = client.post("/api/approvals", json=body)
    assert response.status_code == 201, response.text
    result: dict[str, Any] = response.json()
    return result


def approve(client: TestClient, approval: dict[str, Any]) -> Any:
    return client.post(
        f"/api/approvals/{approval['id']}/approve", json={"fingerprint": approval["fingerprint"]}
    )


# Nothing external works until it is configured


@pytest.mark.parametrize(
    "body",
    [
        EMAIL,
        {"action_type": "document.save", "payload": {"name": "a.md", "content": "x"}},
        {
            "action_type": "calendar.event.create",
            "payload": {
                "title": "t",
                "start": "2026-12-05T10:00:00+05:30",
                "end": "2026-12-05T11:00:00+05:30",
            },
        },
    ],
)
def test_unconfigured_connectors_cannot_even_be_proposed(
    client: TestClient, body: dict[str, Any]
) -> None:
    response = client.post("/api/approvals", json=body)
    assert response.status_code == 422 and "not enabled" in response.json()["detail"]


def test_smtp_without_host_is_refused(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    configure(monkeypatch, connector_email="smtp")
    assert client.post("/api/approvals", json=EMAIL).status_code == 422


# Email through the approval lock


def test_email_is_sent_only_after_approval_and_only_once(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    configure(monkeypatch, connector_email="fake")
    approval = propose(client, EMAIL)
    assert "friend@example.com" in approval["preview"] and "Hello" in approval["preview"]
    assert mail.FAKE.sent == []  # proposing sends nothing
    done = approve(client, approval).json()
    assert done["status"] == "executed" and done["result"]["verified"] is True
    assert done["result"]["simulated"] is True  # the fake never leaves this machine
    assert [m.to for m in mail.FAKE.sent] == [("friend@example.com",)]
    again = approve(client, approval)
    assert again.status_code == 409
    assert len(mail.FAKE.sent) == 1


def test_tampered_email_is_blocked_and_nothing_is_sent(
    client: TestClient, db: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    configure(monkeypatch, connector_email="fake")
    approval = propose(client, EMAIL)
    swapped = {**EMAIL["payload"], "to": ["attacker@example.com"]}  # type: ignore[dict-item]
    db.execute(update(Approval).where(Approval.id == approval["id"]).values(payload=swapped))
    response = approve(client, approval)
    assert response.json()["detail"]["code"] == "payload_tampered"
    assert mail.FAKE.sent == []


def test_expired_rejected_and_wrong_code_send_nothing(
    client: TestClient, db: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    configure(monkeypatch, connector_email="fake")
    expired = propose(client, EMAIL)
    past = datetime.now(UTC) - timedelta(seconds=1)
    db.execute(update(Approval).where(Approval.id == expired["id"]).values(expires_at=past))
    assert approve(client, expired).json()["detail"]["code"] == "expired"
    rejected = propose(client, EMAIL)
    assert client.post(f"/api/approvals/{rejected['id']}/reject").status_code == 200
    assert approve(client, rejected).status_code == 409
    other = propose(client, EMAIL)
    wrong = client.post(f"/api/approvals/{other['id']}/approve", json={"fingerprint": "0" * 64})
    assert wrong.json()["detail"]["code"] == "fingerprint_mismatch"
    assert mail.FAKE.sent == []


def test_parallel_approvals_send_one_email(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.db import SessionLocal

    configure(monkeypatch, connector_email="fake")
    attempts = 4
    barrier = threading.Barrier(attempts, timeout=10)
    real = engine.fingerprint

    def colliding(action_type: str, payload: dict[str, Any]) -> str:
        result = real(action_type, payload)
        if threading.current_thread() is not threading.main_thread():
            barrier.wait()
        return result

    with SessionLocal() as setup:
        user = User(email=f"mail-race-{datetime.now(UTC).timestamp()}@example.com")
        setup.add(user)
        setup.commit()
        approval = engine.propose(setup, user, "email.send", EMAIL["payload"])  # type: ignore[arg-type]
        user_id, approval_id, fp = user.id, approval.id, approval.payload_fingerprint
    monkeypatch.setattr(engine, "fingerprint", colliding)

    def attempt(_: int) -> str:
        with SessionLocal() as s:
            me = s.get(User, user_id)
            assert me is not None
            try:
                return engine.approve_and_execute(s, me, approval_id, fp).status
            except engine.ApprovalError as error:
                return error.code

    with ThreadPoolExecutor(max_workers=attempts) as pool:
        outcomes = list(pool.map(attempt, range(attempts)))
    assert sorted(outcomes) == ["executed"] + ["not_pending"] * (attempts - 1)
    assert len(mail.FAKE.sent) == 1


@pytest.mark.parametrize(
    "payload",
    [
        {"to": ["a@example.com"], "subject": "Hi\nBcc: x@evil.com", "body": "b"},
        {"to": ["a@example.com"], "subject": "Hi\r\nX: y", "body": "b"},
        {"to": ["a@example.com, b@example.com"], "subject": "s", "body": "b"},
        {"to": ["a@b"], "subject": "s", "body": "b"},
        {"to": ["Name <a@example.com>"], "subject": "s", "body": "b"},
        {"to": [], "subject": "s", "body": "b"},
        {"to": [f"u{i}@example.com" for i in range(6)], "subject": "s", "body": "b"},
        {"to": ["a@example.com"], "subject": "s", "body": ""},
        {"to": ["a@example.com"], "subject": "s", "body": "b", "cc": ["x@example.com"]},
    ],
)
def test_unsafe_email_payloads_are_rejected(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, payload: dict[str, Any]
) -> None:
    configure(monkeypatch, connector_email="fake")
    response = client.post("/api/approvals", json={"action_type": "email.send", "payload": payload})
    assert response.status_code == 422


def test_duplicate_recipients_collapse(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    configure(monkeypatch, connector_email="fake")
    body = {**EMAIL, "payload": {**EMAIL["payload"], "to": ["A@x.com", "a@x.com"]}}  # type: ignore[dict-item]
    assert propose(client, body)["payload"]["to"] == ["a@x.com"]


def test_smtp_connector_builds_a_clean_message_and_keeps_the_password_private(
    client: TestClient, db: Session, owner: User, monkeypatch: pytest.MonkeyPatch
) -> None:
    import smtplib

    log: dict[str, Any] = {}

    class FakeSmtp:
        def __init__(self, host: str, port: int, timeout: float) -> None:
            log["server"] = (host, port, timeout)

        def __enter__(self) -> "FakeSmtp":
            return self

        def __exit__(self, *exc: object) -> None:
            return None

        def starttls(self, context: object) -> None:
            log["tls"] = True

        def login(self, user: str, password: str) -> None:
            log["login"] = (user, password)

        def send_message(self, message: Any) -> dict[str, Any]:
            log["message"] = message
            return {}

    monkeypatch.setattr(smtplib, "SMTP", FakeSmtp)
    configure(
        monkeypatch,
        connector_email="smtp",
        smtp_host="smtp.example.test",
        smtp_from="me@example.test",
        smtp_user="me@example.test",
        smtp_password="s3cret-app-password",  # noqa: S106
    )
    approval = propose(client, EMAIL)
    done = approve(client, approval).json()
    assert done["status"] == "executed" and done["result"]["simulated"] is False
    assert log["tls"] and log["server"][0] == "smtp.example.test"
    message = log["message"]
    assert message["To"] == "friend@example.com" and message["Subject"] == "Hello"
    assert message["From"] == "me@example.test"
    stored = str(done) + str([e.details for e in db.query(AuditLog).all()])
    assert "s3cret-app-password" not in stored


def test_smtp_refusal_marks_the_approval_failed(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    import smtplib

    class Refusing:
        def __init__(self, *a: object, **k: object) -> None: ...
        def __enter__(self) -> "Refusing":
            return self

        def __exit__(self, *exc: object) -> None: ...
        def starttls(self, context: object) -> None: ...
        def send_message(self, message: Any) -> dict[str, Any]:
            return {"friend@example.com": (550, b"no")}

    monkeypatch.setattr(smtplib, "SMTP", Refusing)
    configure(monkeypatch, connector_email="smtp", smtp_host="h", smtp_from="me@example.test")
    done = approve(client, propose(client, EMAIL)).json()
    assert done["status"] == "failed"


# Documents


@pytest.fixture
def export(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    folder = tmp_path / "exports"
    configure(monkeypatch, export_dir=str(folder))
    return folder


def document(name: str, content: str = "# Notes\nhello") -> dict[str, Any]:
    return {"action_type": "document.save", "payload": {"name": name, "content": content}}


def test_document_is_saved_after_approval_and_verified(client: TestClient, export: Path) -> None:
    approval = propose(client, document("plan.md"))
    assert not export.exists()  # nothing written yet
    done = approve(client, approval).json()
    assert done["status"] == "executed" and done["result"]["verified"] is True
    assert (export / "plan.md").read_text() == "# Notes\nhello"


def test_existing_document_is_never_overwritten(client: TestClient, export: Path) -> None:
    approve(client, propose(client, document("plan.md", "original")))
    second = approve(client, propose(client, document("plan.md", "replacement"))).json()
    assert second["status"] == "failed"
    assert (export / "plan.md").read_text() == "original"


@pytest.mark.parametrize(
    "name",
    [
        "../escape.md",
        "a/b.md",
        "/etc/passwd.md",
        "..md",
        "x.exe",
        "x.md.sh",
        ".hidden.md",
        "a\\b.md",
        "",
    ],
)
def test_unsafe_document_names_are_rejected(client: TestClient, export: Path, name: str) -> None:
    assert client.post("/api/approvals", json=document(name)).status_code == 422
    assert not export.exists()


def test_relative_export_dir_is_refused(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    configure(monkeypatch, export_dir="relative/folder")
    assert client.post("/api/approvals", json=document("a.md")).status_code == 422


# Calendar


def event(**changes: Any) -> dict[str, Any]:
    payload = {
        "title": "Mock test, paper 1; bring ID",
        "start": "2026-12-05T10:00:00+05:30",
        "end": "2026-12-05T13:00:00+05:30",
        "notes": "Line one\nLine two",
        **changes,
    }
    return {"action_type": "calendar.event.create", "payload": payload}


def test_event_becomes_a_valid_ics_file_after_approval(client: TestClient, export: Path) -> None:
    approval = propose(client, event())
    uid = approval["payload"]["uid"]
    done = approve(client, approval).json()
    assert done["status"] == "executed" and done["result"]["verified"] is True
    text = (export / done["result"]["file"]).read_bytes().decode()
    assert text.startswith("BEGIN:VCALENDAR\r\n") and text.endswith("END:VCALENDAR\r\n")
    assert f"UID:{uid}@mysoul.local" in text
    assert "DTSTART:20261205T043000Z" in text and "DTEND:20261205T073000Z" in text
    assert r"SUMMARY:Mock test\, paper 1\; bring ID" in text
    assert "DESCRIPTION:Line one" + chr(92) + "nLine two" in text


def test_event_cannot_be_saved_twice(client: TestClient, export: Path) -> None:
    approval = propose(client, event())
    approve(client, approval)
    assert approve(client, approval).status_code == 409
    assert len(list(export.iterdir())) == 1


@pytest.mark.parametrize(
    "changes",
    [
        {"start": "2026-12-05T10:00:00"},  # no time zone
        {"end": "2026-12-05T10:00:00+05:30"},  # ends when it starts
        {"end": "2026-12-05T09:00:00+05:30"},  # ends before it starts
        {"end": "2026-12-07T10:00:00+05:30"},  # longer than 24 hours
        {"title": "Two\nlines"},
        {"uid": "../../x"},
    ],
)
def test_bad_events_are_rejected(client: TestClient, export: Path, changes: dict[str, Any]) -> None:
    assert client.post("/api/approvals", json=event(**changes)).status_code == 422
