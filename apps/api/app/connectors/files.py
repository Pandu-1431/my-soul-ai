"""Local file outputs: calendar events as .ics and documents as text/Markdown files.

Both write only inside `export_dir`, refuse to overwrite, and read back what they wrote so the
approval engine can verify the outcome. Only called from approved actions.
"""

import hashlib
import re
from datetime import UTC, datetime
from pathlib import Path

from app.config import Settings, get_settings
from app.connectors.errors import ConnectorUnavailable

SAFE_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 _.\-]{0,99}\.(md|txt)$")
MAX_DOCUMENT_CHARS = 100_000


def export_dir(settings: Settings | None = None) -> Path:
    settings = settings or get_settings()
    if not settings.export_dir:
        raise ConnectorUnavailable("File outputs are not enabled (set MYSOUL_EXPORT_DIR)")
    folder = Path(settings.export_dir).expanduser()
    if not folder.is_absolute():
        raise ConnectorUnavailable("MYSOUL_EXPORT_DIR must be an absolute path")
    return folder


def _write_new(folder: Path, name: str, data: bytes) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    target = (folder / name).resolve()
    if target.parent != folder.resolve():
        raise ValueError("File name is outside the export folder")
    with target.open("xb") as handle:  # "x": fail instead of overwriting an existing file
        handle.write(data)
    return target


def save_document(name: str, content: str, settings: Settings | None = None) -> tuple[str, str]:
    """Write the file; returns (file name, SHA-256 of the content)."""
    if not SAFE_NAME.fullmatch(name):
        raise ValueError("Document name must be a plain .md or .txt file name")
    data = content.encode()
    _write_new(export_dir(settings), name, data)
    return name, hashlib.sha256(data).hexdigest()


def document_matches(name: str, sha256: str, settings: Settings | None = None) -> bool:
    path = export_dir(settings) / name
    return path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == sha256


def _escape(text: str) -> str:
    return (
        text.replace("\\", "\\\\").replace(";", "\;").replace(",", "\\,").replace("\r", "")
        .replace("\n", "\\n")
    )  # fmt: skip


def _stamp(moment: datetime) -> str:
    return moment.astimezone(UTC).strftime("%Y%m%dT%H%M%SZ")


def save_event(
    uid: str, title: str, start: datetime, end: datetime, notes: str,
    settings: Settings | None = None,
) -> str:  # fmt: skip
    """Write <uid>.ics (RFC 5545); returns the file name."""
    lines = [
        "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//MY SOUL AI//EN", "BEGIN:VEVENT",
        f"UID:{uid}@mysoul.local", f"DTSTAMP:{_stamp(datetime.now(UTC))}",
        f"DTSTART:{_stamp(start)}", f"DTEND:{_stamp(end)}", f"SUMMARY:{_escape(title)}",
        *([f"DESCRIPTION:{_escape(notes)}"] if notes else []),
        "END:VEVENT", "END:VCALENDAR",
    ]  # fmt: skip
    name = f"event-{uid}.ics"
    _write_new(export_dir(settings), name, ("\r\n".join(lines) + "\r\n").encode())
    return name


def event_matches(name: str, uid: str, settings: Settings | None = None) -> bool:
    path = export_dir(settings) / name
    return path.is_file() and f"UID:{uid}@mysoul.local" in path.read_text()
