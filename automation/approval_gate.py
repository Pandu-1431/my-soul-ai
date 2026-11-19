import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QUEUE = ROOT / "automation/task_queue.json"

ALLOWED = {"verify_project", "check_routes"}
BLOCKED = {"development_changes"}

def validate(data):
    if not isinstance(data, dict):
        raise ValueError("Queue must be an object")

    tasks = data.get("tasks")

    if not isinstance(tasks, list):
        raise ValueError("Tasks must be a list")

    seen = set()

    for task in tasks:
        if not isinstance(task, dict):
            raise ValueError("Invalid task")

        task_id = task.get("id")

        if not isinstance(task_id, str):
            raise ValueError("Invalid task ID")

        if task_id in seen:
            raise ValueError("Duplicate task: " + task_id)

        seen.add(task_id)

        approved = task.get("approved")
        enabled = task.get("enabled")

        if type(approved) is not bool or type(enabled) is not bool:
            raise ValueError("Approval flags must be boolean")

        if task_id in BLOCKED:
            if approved or enabled:
                raise ValueError("Development changes are blocked")

        elif task_id not in ALLOWED:
            raise ValueError("Unknown task: " + task_id)

        elif enabled and not approved:
            raise ValueError("Enabled task lacks approval")

    return True

def main():
    print("===== AUTOMATION APPROVAL CHECK =====")

    data = json.loads(QUEUE.read_text())
    validate(data)

    print("PASS - Queue approval validation")
    print("PASS - Unknown tasks rejected")
    print("PASS - Development changes restricted")
    print("===== APPROVAL CHECK COMPLETE =====")

if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("STOP -", exc)
        sys.exit(1)
