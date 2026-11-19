
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPORTS = ROOT / "reports"
REPORTS.mkdir(exist_ok=True)

def main():
    from approval_gate import validate
    import json as _approval_json
    from pathlib import Path as _ApprovalPath
    _approval_queue = _ApprovalPath(__file__).resolve().parent / 'task_queue.json'
    validate(_approval_json.loads(_approval_queue.read_text()))
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    report = REPORTS / ("night_" + stamp + ".json")
    result = {
        "started_at": datetime.now(timezone.utc).isoformat(),
        "mode": "night",
        "status": "started",
        "tasks": []
    }

    try:
        approved_scripts = [
            ("approved_queue", "queue_worker.py"),
            ("approved_verification", "controller.py")
        ]

        for name, script in approved_scripts:
            command = [
                sys.executable,
                str(ROOT / "automation" / script)
            ]

            if script == "controller.py":
                command.append("night")

            completed = subprocess.run(
                command,
                cwd=ROOT,
                capture_output=True,
                text=True,
                timeout=180
            )

            result["tasks"].append({
                "name": name,
                "returncode": completed.returncode,
                "stdout": completed.stdout[-8000:],
                "stderr": completed.stderr[-3000:]
            })

            if completed.returncode != 0:
                raise RuntimeError(
                    name + " failed; remaining tasks stopped"
                )

        result["status"] = "completed"

    except Exception as exc:
        result["status"] = "stopped"
        result["error"] = str(exc)

    finally:
        result["finished_at"] = (
            datetime.now(timezone.utc).isoformat()
        )
        report.write_text(json.dumps(result, indent=2))
        print("NIGHT STATUS:", result["status"])
        print("MORNING REPORT:", report)

    if result["status"] != "completed":
        sys.exit(1)

if __name__ == "__main__":
    import fcntl

    lock_path = ROOT / "automation/night.lock"

    with lock_path.open("a+") as lock:
        try:
            fcntl.flock(
                lock.fileno(),
                fcntl.LOCK_EX | fcntl.LOCK_NB
            )
        except BlockingIOError:
            print("STOP - Night automation already running")
            sys.exit(2)

        try:
            main()
        finally:
            fcntl.flock(
                lock.fileno(),
                fcntl.LOCK_UN
            )
