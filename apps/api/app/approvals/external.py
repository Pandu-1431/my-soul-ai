"""Actions that reach outside the app: email, calendar files, document files (M8).

They run only through app/approvals/engine.py after the owner approves the exact payload.
`ready` refuses at proposal time when the connector is not configured.
"""

import re
import uuid
from datetime import datetime, timedelta
from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator
from sqlalchemy.orm import Session

from app.connectors import files
from app.connectors.mail import Outgoing, mail_connector
from app.models import User

ADDRESS = re.compile(r"^[^@\s,;<>\"]+@[^@\s,;<>\"]+\.[^@\s,;<>\"]+$")
MAX_RECIPIENTS = 5
MAX_EVENT = timedelta(hours=24)
OneLine = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]


def _one_line(value: str) -> str:
    if "\r" in value or "\n" in value:
        raise ValueError("Must be a single line")
    return value


# email.send


class EmailPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    to: list[str] = Field(min_length=1, max_length=MAX_RECIPIENTS)
    subject: OneLine
    body: str = Field(min_length=1, max_length=20_000)

    @field_validator("to")
    @classmethod
    def valid_addresses(cls, value: list[str]) -> list[str]:
        cleaned = [a.strip().lower() for a in value]
        if any(not ADDRESS.fullmatch(a) for a in cleaned):
            raise ValueError("Every recipient must be a plain email address")
        return list(dict.fromkeys(cleaned))

    _subject_line = field_validator("subject")(_one_line)


def describe_email(p: EmailPayload) -> str:
    return f'Send an email to {", ".join(p.to)}, subject "{p.subject}": {p.body[:200]}'


def send_email(session: Session, user: User, p: EmailPayload) -> dict[str, Any]:
    connector = mail_connector()
    sent = connector.send(Outgoing(tuple(p.to), p.subject, p.body))
    return {
        "message_id": sent.message_id,
        "accepted": sent.accepted,
        "simulated": _is_fake(connector),  # true: nothing left this machine
    }


def _is_fake(connector: object) -> bool:
    return type(connector).__name__ == "FakeMail"


def email_accepted(session: Session, user: User, result: dict[str, Any]) -> bool:
    return bool(result.get("accepted")) and mail_connector().confirm(str(result["message_id"]))


def email_ready() -> None:
    mail_connector()


# calendar.event.create


class EventPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    uid: str = Field(default_factory=lambda: uuid.uuid4().hex, pattern=r"^[0-9a-f]{32}$")
    title: OneLine
    start: datetime
    end: datetime
    notes: str = Field(default="", max_length=2000)

    _title_line = field_validator("title")(_one_line)

    @field_validator("start", "end")
    @classmethod
    def has_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None:
            raise ValueError("Include a time zone, e.g. +05:30")
        return value

    def model_post_init(self, __context: Any) -> None:
        if not self.start < self.end:
            raise ValueError("The event must end after it starts")
        if self.end - self.start > MAX_EVENT:
            raise ValueError("An event can be at most 24 hours long")


def describe_event(p: EventPayload) -> str:
    return f'Save calendar event "{p.title}" from {p.start.isoformat()} to {p.end.isoformat()}'


def create_event(session: Session, user: User, p: EventPayload) -> dict[str, Any]:
    name = files.save_event(p.uid, p.title, p.start, p.end, p.notes)
    return {"file": name, "uid": p.uid}


def event_saved(session: Session, user: User, result: dict[str, Any]) -> bool:
    return files.event_matches(str(result["file"]), str(result["uid"]))


# document.save


def files_ready() -> None:
    files.export_dir()


class DocumentPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=100)
    content: str = Field(min_length=1, max_length=files.MAX_DOCUMENT_CHARS)

    @field_validator("name")
    @classmethod
    def plain_name(cls, value: str) -> str:
        if not files.SAFE_NAME.fullmatch(value):
            raise ValueError("Use a plain file name ending in .md or .txt")
        return value


def describe_document(p: DocumentPayload) -> str:
    return f'Save a document "{p.name}" ({len(p.content)} characters): {p.content[:200]}'


def save_document(session: Session, user: User, p: DocumentPayload) -> dict[str, Any]:
    name, digest = files.save_document(p.name, p.content)
    return {"file": name, "sha256": digest}


def document_saved(session: Session, user: User, result: dict[str, Any]) -> bool:
    return files.document_matches(str(result["file"]), str(result["sha256"]))
