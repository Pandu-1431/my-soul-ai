# Connectors (M8)

External effects exist only as approval actions (`app/approvals/external.py`): the owner sees the
exact content, approves its fingerprint, and the engine runs it once, verifies it and audits it.
Connectors (`app/connectors/`) are never called anywhere else.

| Action | What it does | Needs | Verified by |
|---|---|---|---|
| `email.send` | Sends a plain-text email (max 5 recipients) | `MYSOUL_CONNECTOR_EMAIL=smtp` + SMTP settings (Gmail: app password) | server accepted it (delivery itself cannot be proven; the result says so) |
| `calendar.event.create` | Writes an `.ics` file you can open or import into any calendar | `MYSOUL_EXPORT_DIR` | file read back, UID present |
| `document.save` | Writes a `.md`/`.txt` file | `MYSOUL_EXPORT_DIR` | SHA-256 of the file read back |

## Safety rules (tested)
- Disabled by default; proposing is refused with a clear message until configured.
- Email: single-line subject, plain addresses only (no names, lists, CR/LF), at most 5 recipients.
- Files: plain `.md`/`.txt` names only, never outside the export folder, never overwrite.
- Events: time zone required, must end after start, at most 24 hours; text is escaped.
- SMTP password never appears in results or the audit log.
- A real email is never sent in tests (fake outbox or patched smtplib).

## Not built yet (needs your accounts)
Google Calendar/Gmail OAuth (direct inbox and calendar access) and social posting. They plug in
as more `Action`s behind the same engine.
