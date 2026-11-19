
import argparse
import ast
import json
import sqlite3
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AUTOMATION = ROOT / "automation"
REPORTS = ROOT / "reports"
REPORTS.mkdir(exist_ok=True)

APPROVED = {
    "verify": {
        "description": "Read-only project verification",
        "script": "verify.py"
    }
}

def verify_project():
    main = ROOT / "main.py"
    ast.parse(main.read_text())

    db = ROOT / "database/mysoul.db"
    uri = db.resolve().as_uri() + "?mode=ro"

    with sqlite3.connect(uri, uri=True) as con:
        integrity = con.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0]

        if integrity != "ok":
            raise RuntimeError("Database integrity failure")

        counts = {
            name: con.execute(
                "SELECT COUNT(*) FROM " + name
            ).fetchone()[0]
            for name in ("notes", "messages", "conversations")
        }

    return counts

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "mode",
        choices=["day", "night", "status"]
    )
    args = parser.parse_args()

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    report = REPORTS / ("controller_" + stamp + ".json")

    result = {
        "mode": args.mode,
        "timestamp": stamp,
        "status": "started",
        "tasks": []
    }

    try:
        result["database_before"] = verify_project()

        if args.mode == "status":
            result["status"] = "healthy"

        else:
            task = APPROVED["verify"]
            script = AUTOMATION / task["script"]

            if not script.is_file():
                raise RuntimeError(
                    "Approved verification script missing"
                )

            completed = subprocess.run(
                [sys.executable, str(script)],
                cwd=ROOT,
                capture_output=True,
                text=True,
                timeout=120
            )

            result["tasks"].append({
                "name": "verify",
                "returncode": completed.returncode,
                "stdout": completed.stdout[-5000:],
                "stderr": completed.stderr[-3000:]
            })

            if completed.returncode != 0:
                raise RuntimeError("Verification task failed")

            result["status"] = "completed"

        result["database_after"] = verify_project()

        if result["database_before"] != result["database_after"]:
            raise RuntimeError("Database counts changed")

    except Exception as exc:
        result["status"] = "stopped"
        result["error"] = str(exc)

    finally:
        report.write_text(
            json.dumps(result, indent=2)
        )
        print(json.dumps(result, indent=2))
        print("REPORT:", report)

    if result["status"] == "stopped":
        sys.exit(1)

if __name__ == "__main__":
    main()
