
import ast
import json
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QUEUE = ROOT / "automation/task_queue.json"
REPORTS = ROOT / "reports"

ALLOWED = {"verify_project", "check_routes"}

def run_task(task_id):
    if task_id == "verify_project":
        source = (ROOT / "main.py").read_text()
        ast.parse(source)
        assert "MY_SOUL_AI_CENTRAL_BRAIN_V4_CHAT_V1" in source

        db = ROOT / "database/mysoul.db"
        with sqlite3.connect(
            db.resolve().as_uri() + "?mode=ro",
            uri=True
        ) as con:
            assert con.execute(
                "PRAGMA integrity_check"
            ).fetchone()[0] == "ok"

        return "Application syntax and database integrity verified"

    if task_id == "check_routes":
        if str(ROOT) not in sys.path:
            sys.path.insert(0, str(ROOT))

        from main import app

        count = len(app.routes)
        assert count == 22, (
            "STOP - Expected 22 registered routes, found "
            + str(count)
        )

        return "Registered application routes verified: " + str(count)

    raise RuntimeError("Task not allowed")

def main():
    config = json.loads(QUEUE.read_text())
    assert config["version"] == 1
    assert config["mode"] == "manual_approval"

    report = {
        "timestamp": datetime.now().isoformat(),
        "status": "started",
        "tasks": []
    }

    try:
        for task in config["tasks"]:
            if not task.get("enabled"):
                continue

            task_id = task["id"]

            if task_id not in ALLOWED:
                raise RuntimeError("Unapproved task type")

            if task.get("approved") is not True:
                raise RuntimeError("Task lacks approval")

            result = run_task(task_id)

            report["tasks"].append({
                "id": task_id,
                "status": "passed",
                "result": result
            })

            print("PASS -", task_id, "-", result)

        report["status"] = "completed"

    except Exception as exc:
        report["status"] = "stopped"
        report["error"] = str(exc)
        print("STOP -", exc)

    finally:
        REPORTS.mkdir(exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        path = REPORTS / ("queue_" + stamp + ".json")
        path.write_text(json.dumps(report, indent=2))
        print("REPORT:", path)

    if report["status"] != "completed":
        sys.exit(1)

if __name__ == "__main__":
    main()
