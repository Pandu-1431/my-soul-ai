"""Deploy helpers: production preflight and database backup/verify."""

import json
import os
import stat
from pathlib import Path

import pytest
from pydantic import SecretStr
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from app.config import Settings
from app.ops import backup, preflight

GOOD = {
    "env": "production",
    "database_url": "postgresql+psycopg://user:dbpass@db.example.com/mysoul?sslmode=require",
    "ai_provider": "gemini",
    "ai_api_key": SecretStr("key-abc"),
    "trust_proxy_headers": True,
    "allowed_origins": ["https://mysoul.example.com"],
    "connector_email": "disabled",
    "export_dir": "",
}


def settings(**changes: object) -> Settings:
    return Settings(_env_file=None, **{**GOOD, **changes})  # type: ignore[arg-type]


def errors(**changes: object) -> list[str]:
    return [f.message for f in preflight.check(settings(**changes)) if f.level == "error"]


def test_a_correct_production_setup_has_no_findings() -> None:
    assert preflight.check(settings()) == []


@pytest.mark.parametrize(
    ("changes", "fragment"),
    [
        ({"env": "development"}, "MYSOUL_ENV"),
        ({"database_url": "postgresql+psycopg://localhost:5432/mysoul_dev"}, "local database"),
        (
            {"database_url": "postgresql+psycopg://user@db.example.com/x?sslmode=require"},
            "no password",
        ),
        ({"ai_api_key": SecretStr("")}, "AI_API_KEY"),
        ({"connector_email": "fake"}, "fake"),
        ({"connector_email": "smtp"}, "SMTP_HOST"),
        (
            {"connector_email": "smtp", "smtp_host": "h", "smtp_from": "a@b.co"},
            "SMTP_PASSWORD",
        ),
    ],
)
def test_each_unsafe_setting_is_an_error(changes: dict[str, object], fragment: str) -> None:
    assert any(fragment in message for message in errors(**changes))


@pytest.mark.parametrize(
    ("changes", "fragment"),
    [
        ({"ai_provider": "mock"}, "mock"),
        ({"trust_proxy_headers": False}, "PROXY"),
        ({"allowed_origins": ["http://localhost:3000"]}, "localhost"),
        ({"export_dir": "/tmp/x"}, "EXPORT_DIR"),  # noqa: S108
        ({"database_url": "postgresql+psycopg://u:p@db.example.com/x"}, "sslmode"),
    ],
)
def test_softer_problems_are_warnings_not_errors(changes: dict[str, object], fragment: str) -> None:
    found = preflight.check(settings(**changes))
    assert errors(**changes) == []
    assert any(f.level == "warning" and fragment in f.message for f in found)


def test_preflight_never_prints_secrets_and_sets_the_exit_code(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    bad = settings(
        env="development",
        database_url="postgresql+psycopg://user:topsecretpw@localhost/x",
        ai_api_key=SecretStr("sk-very-secret"),
        smtp_password=SecretStr("smtp-secret"),
    )
    monkeypatch.setattr(preflight, "get_settings", lambda: bad)
    with pytest.raises(SystemExit) as exit_info:
        preflight.main()
    output = capsys.readouterr().out
    assert exit_info.value.code == 1
    assert "topsecretpw" not in output and "sk-very-secret" not in output
    assert "smtp-secret" not in output

    monkeypatch.setattr(preflight, "get_settings", lambda: settings())
    with pytest.raises(SystemExit) as ok:
        preflight.main()
    assert ok.value.code == 0


# Backup


def test_password_and_tls_travel_in_the_environment_not_the_command_line() -> None:
    url = make_url("postgresql+psycopg://me:s3cr3t@db.example.com:6543/mysoul?sslmode=require")
    args, env = backup.connection(url)
    assert "s3cr3t" not in " ".join(args)
    assert env["PGPASSWORD"] == "s3cr3t" and env["PGSSLMODE"] == "require"
    assert args == ["-d", "mysoul", "-h", "db.example.com", "-p", "6543", "-U", "me"]


def test_prune_keeps_only_the_newest_dumps_and_their_counts(tmp_path: Path) -> None:
    for day in range(1, 6):
        dump = tmp_path / f"mysoul-2026120{day}-000000.dump"
        dump.write_bytes(b"x")
        dump.with_suffix(".counts.json").write_text("{}")
    (tmp_path / "notes.txt").write_text("keep me")
    removed = backup.prune(tmp_path, keep=2)
    assert [p.name for p in removed] == [
        "mysoul-20261201-000000.dump",
        "mysoul-20261202-000000.dump",
        "mysoul-20261203-000000.dump",
    ]
    left = sorted(p.name for p in tmp_path.iterdir())
    assert left == [
        "mysoul-20261204-000000.counts.json",
        "mysoul-20261204-000000.dump",
        "mysoul-20261205-000000.counts.json",
        "mysoul-20261205-000000.dump",
        "notes.txt",
    ]


def test_latest_picks_the_newest_and_fails_when_empty(tmp_path: Path) -> None:
    with pytest.raises(backup.BackupError):
        backup.latest(tmp_path)
    for name in ("mysoul-20261201-000000.dump", "mysoul-20261202-000000.dump"):
        (tmp_path / name).write_bytes(b"x")
    assert backup.latest(tmp_path).name == "mysoul-20261202-000000.dump"


def test_backup_restores_and_verification_catches_a_wrong_count(tmp_path: Path) -> None:
    try:
        backup.tool("pg_dump")
        backup.tool("pg_restore")
    except backup.BackupError:
        pytest.skip("PostgreSQL client tools are not installed")
    folder = tmp_path / "backups"
    try:
        dump = backup.backup(folder)
    except backup.BackupError as error:
        if "version" in str(error):
            pytest.skip("pg_dump and the server have different versions")
        raise
    assert stat.S_IMODE(dump.stat().st_mode) == 0o600
    assert stat.S_IMODE(folder.stat().st_mode) == 0o700
    sidecar = dump.with_suffix(".counts.json")
    counts = json.loads(sidecar.read_text())
    assert "users" in counts and "orchestration_runs" in counts

    scratch = "mysoul_restore_check_test"
    assert backup.verify(dump, scratch) == counts

    counts["users"] += 1  # pretend the dump lost a row
    sidecar.write_text(json.dumps(counts))
    with pytest.raises(backup.BackupError, match="users"):
        backup.verify(dump, scratch)

    admin = create_engine(os.environ["MYSOUL_DATABASE_URL"].rsplit("/", 1)[0] + "/postgres")
    with admin.connect() as conn:  # the scratch database is always cleaned up
        found = conn.execute(
            text("SELECT 1 FROM pg_database WHERE datname = :n"), {"n": scratch}
        ).first()
    admin.dispose()
    assert found is None


def test_verify_refuses_a_backup_without_counts(tmp_path: Path) -> None:
    dump = tmp_path / "mysoul-20261201-000000.dump"
    dump.write_bytes(b"x")
    with pytest.raises(backup.BackupError):
        backup.verify(dump)
