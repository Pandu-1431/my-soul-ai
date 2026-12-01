"""Back up the database and prove the backup restores.

Usage (from apps/api; reads MYSOUL_DATABASE_URL):
    .venv/bin/python -m app.ops.backup backup [DIR]   # default ~/MySoulBackups, keeps 14
    .venv/bin/python -m app.ops.backup verify [FILE]  # restore into a scratch local database

Backups contain personal data: they are written 0600 in a 0700 folder and must stay outside the
repo. The password reaches pg_dump through the environment, never the command line. A backup is
only trusted after `verify` restores it and the row counts match those taken at dump time.
"""

import json
import os
import shutil
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL, make_url

from app.config import get_settings

HOMEBREW_BIN = Path("/opt/homebrew/opt/postgresql@17/bin")
DEFAULT_DIR = Path("~/MySoulBackups")
KEEP = 14
SCRATCH_DB = "mysoul_restore_check"
STAMP = "%Y%m%d-%H%M%S"


class BackupError(Exception):
    pass


def tool(name: str) -> str:
    for folder in (HOMEBREW_BIN, *map(Path, os.environ.get("PATH", "").split(os.pathsep))):
        candidate = folder / name
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return str(candidate)
    raise BackupError(f"{name} not found; install PostgreSQL client tools")


def connection(url: URL) -> tuple[list[str], dict[str, str]]:
    """libpq arguments and environment for a SQLAlchemy URL (password and TLS via env)."""
    args = ["-d", url.database or ""]
    if url.host:
        args += ["-h", url.host]
    if url.port:
        args += ["-p", str(url.port)]
    if url.username:
        args += ["-U", url.username]
    env = dict(os.environ)
    if url.password:
        env["PGPASSWORD"] = url.password
    if sslmode := url.query.get("sslmode"):
        env["PGSSLMODE"] = str(sslmode)
    return args, env


def table_counts(url: URL | str) -> dict[str, int]:
    engine = create_engine(url)
    try:
        with engine.connect() as conn:
            names = conn.execute(
                text("SELECT tablename FROM pg_tables WHERE schemaname = 'public' ORDER BY 1")
            ).scalars()
            # Names come from the catalogue and are quoted, never from user input.
            return {
                n: conn.execute(text(f'SELECT count(*) FROM "{n}"')).scalar_one()  # noqa: S608
                for n in list(names)
            }
    finally:
        engine.dispose()


def prune(folder: Path, keep: int = KEEP) -> list[Path]:
    dumps = sorted(folder.glob("mysoul-*.dump"))
    old = dumps[:-keep] if keep > 0 else dumps
    for dump in old:
        dump.unlink()
        dump.with_suffix(".counts.json").unlink(missing_ok=True)
    return old


def backup(destination: Path | None = None, keep: int = KEEP) -> Path:
    folder = (destination or DEFAULT_DIR).expanduser()
    folder.mkdir(parents=True, exist_ok=True)
    folder.chmod(0o700)
    url = make_url(get_settings().database_url)
    target = folder / f"mysoul-{datetime.now(UTC).strftime(STAMP)}.dump"
    counts = table_counts(url)
    args, env = connection(url)
    command = [tool("pg_dump"), "-Fc", "--no-owner", *args, "-f", str(target)]
    result = subprocess.run(command, env=env, capture_output=True, text=True, check=False)  # noqa: S603
    if result.returncode != 0:
        target.unlink(missing_ok=True)
        raise BackupError(f"pg_dump failed: {result.stderr.strip()[:300]}")
    target.chmod(0o600)
    sidecar = target.with_suffix(".counts.json")
    sidecar.write_text(json.dumps(counts, indent=1))  # row counts only, no content
    sidecar.chmod(0o600)
    prune(folder, keep)
    return target


def verify(dump: Path, scratch_db: str = SCRATCH_DB) -> dict[str, int]:
    """Restore into a scratch database on the local server, compare counts, drop the scratch."""
    sidecar = dump.with_suffix(".counts.json")
    if not dump.is_file() or not sidecar.is_file():
        raise BackupError("Backup or its counts file is missing")
    expected: dict[str, int] = json.loads(sidecar.read_text())
    source = make_url(get_settings().database_url)
    if (source.host or "") in ("", "localhost", "127.0.0.1"):
        scratch = source.set(database=scratch_db)  # same local server and credentials
    else:  # never restore onto a hosted database: use this machine's server
        scratch = URL.create("postgresql+psycopg", host="localhost", port=5432, database=scratch_db)
    admin = create_engine(scratch.set(database="postgres"), isolation_level="AUTOCOMMIT")
    try:
        with admin.connect() as conn:
            conn.execute(text(f'DROP DATABASE IF EXISTS "{scratch_db}"'))
            conn.execute(text(f'CREATE DATABASE "{scratch_db}"'))
        args, env = connection(scratch)
        command = [tool("pg_restore"), "--no-owner", "--exit-on-error", *args, str(dump)]
        result = subprocess.run(command, env=env, capture_output=True, text=True, check=False)  # noqa: S603
        if result.returncode != 0:
            raise BackupError(f"pg_restore failed: {result.stderr.strip()[:300]}")
        restored = table_counts(scratch)
    finally:
        with admin.connect() as conn:
            conn.execute(text(f'DROP DATABASE IF EXISTS "{scratch_db}"'))
        admin.dispose()
    if restored != expected:
        diff = sorted(
            t for t in expected.keys() | restored.keys() if expected.get(t) != restored.get(t)
        )
        raise BackupError(f"Restored data differs from the backup in: {', '.join(diff)}")
    return restored


def latest(folder: Path | None = None) -> Path:
    dumps = sorted((folder or DEFAULT_DIR).expanduser().glob("mysoul-*.dump"))
    if not dumps:
        raise BackupError("No backups found")
    return dumps[-1]


def main() -> None:
    action = sys.argv[1] if len(sys.argv) > 1 else ""
    try:
        if action == "backup":
            path = backup(Path(sys.argv[2]) if len(sys.argv) > 2 else None)
            print(
                f"Backup written: {path} ({shutil.disk_usage(path.parent).free // 2**20} MB free)"
            )
        elif action == "verify":
            counts = verify(Path(sys.argv[2]).expanduser() if len(sys.argv) > 2 else latest())
            print(f"Restore verified: {len(counts)} tables, {sum(counts.values())} rows match.")
        else:
            sys.exit("Usage: python -m app.ops.backup backup [DIR] | verify [FILE]")
    except BackupError as error:
        sys.exit(f"FAILED: {error}")


if __name__ == "__main__":
    main()
