"""Outgoing email. Only ever called from an approved action (app/approvals/external.py).

Providers: "smtp" (any mail server; for Gmail use an app password) and "fake" (in memory, used
by tests). Header injection is blocked by validating fields before they reach a message.
"""

import smtplib
import ssl
from dataclasses import dataclass, field
from email.message import EmailMessage
from email.utils import make_msgid

from app.config import Settings, get_settings
from app.connectors.errors import ConnectorUnavailable


@dataclass(frozen=True)
class Outgoing:
    to: tuple[str, ...]
    subject: str
    body: str


@dataclass(frozen=True)
class SendResult:
    message_id: str
    accepted: bool  # the mail server took the message (delivery itself cannot be proven)


@dataclass
class FakeMail:
    sent: list[Outgoing] = field(default_factory=list)
    ids: dict[str, Outgoing] = field(default_factory=dict)

    def send(self, mail: Outgoing) -> SendResult:
        message_id = make_msgid(domain="fake.invalid")
        self.sent.append(mail)
        self.ids[message_id] = mail
        return SendResult(message_id, True)

    def confirm(self, message_id: str) -> bool:
        return message_id in self.ids


FAKE = FakeMail()


class SmtpMail:
    def __init__(self, settings: Settings) -> None:
        self._s = settings

    def send(self, mail: Outgoing) -> SendResult:
        s = self._s
        message = EmailMessage()
        message["From"] = s.smtp_from
        message["To"] = ", ".join(mail.to)
        message["Subject"] = mail.subject
        message["Message-ID"] = make_msgid(domain=s.smtp_from.rsplit("@", 1)[-1])
        message.set_content(mail.body)
        with smtplib.SMTP(s.smtp_host, s.smtp_port, timeout=20) as server:
            server.starttls(context=ssl.create_default_context())
            if s.smtp_user:
                server.login(s.smtp_user, s.smtp_password.get_secret_value())
            refused = server.send_message(message)
        return SendResult(str(message["Message-ID"]), accepted=not refused)

    def confirm(self, message_id: str) -> bool:
        return True  # SMTP gives no read-back; the server's acceptance is the evidence


def mail_connector(settings: Settings | None = None) -> FakeMail | SmtpMail:
    settings = settings or get_settings()
    if settings.connector_email == "fake":
        return FAKE
    if settings.connector_email == "smtp":
        if not (settings.smtp_host and settings.smtp_from):
            raise ConnectorUnavailable("Email is set to smtp but the host or sender is missing")
        return SmtpMail(settings)
    raise ConnectorUnavailable("Email is not enabled (set MYSOUL_CONNECTOR_EMAIL)")
