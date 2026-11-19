from pathlib import Path
import json
import sqlite3

root = Path(__file__).resolve().parent.parent
reports = root / "reports"

print("===== MY SOUL AI: MORNING STATUS =====")

files = sorted(
    reports.glob("night_*.json"),
    key=lambda p: p.stat().st_mtime_ns
)

if not files:
    print("NIGHT REPORT: NOT FOUND")
else:
    latest = files[-1]
    print("REPORT:", latest.name)

    try:
        result = json.loads(latest.read_text())
        print("STATUS:", result.get("status", "unknown"))

        for task in result.get("tasks", []):
            name = task.get("name", "unnamed")
            code = task.get("returncode")
            print(
                "TASK:",
                name,
                "PASS" if code == 0 else "REVIEW"
            )
    except (OSError, ValueError) as exc:
        print("REPORT ERROR:", str(exc))

pidfile = root / "automation/night_safe.pid"
print(
    "PID FILE:",
    "PRESENT" if pidfile.exists() else "CLEAN"
)

db = root / "database/mysoul.db"
uri = db.resolve().as_uri() + "?mode=ro"

with sqlite3.connect(uri, uri=True) as con:
    integrity = con.execute(
        "PRAGMA integrity_check"
    ).fetchone()[0]

    print("DATABASE:", integrity)

    for table in ("notes", "messages", "conversations"):
        count = con.execute(
            "SELECT COUNT(*) FROM " + table
        ).fetchone()[0]
        print(table.upper() + ":", count)

print("===== MORNING STATUS COMPLETE =====")
