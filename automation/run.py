import ast
import json
import os
import shutil
import signal
import socket
import sqlite3
import subprocess
import sys
import time
import urllib.request
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.chdir(ROOT)
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
backup = ROOT / "backups" / ("automation_" + stamp)
report_dir = ROOT / "reports"
report_dir.mkdir(exist_ok=True)
report = report_dir / ("automation_" + stamp + ".txt")
lines = []

def log(message):
    message = str(message)
    lines.append(message)
    print(message, flush=True)

def verify(condition, message):
    if not condition:
        raise RuntimeError(message)
    log("PASS - " + message)

def counts():
    db = ROOT / "database/mysoul.db"
    uri = db.resolve().as_uri() + "?mode=ro"
    with sqlite3.connect(uri, uri=True) as con:
        verify(
            con.execute("PRAGMA integrity_check").fetchone()[0] == "ok",
            "Database integrity"
        )
        return {
            t: con.execute(
                "SELECT COUNT(*) FROM " + t
            ).fetchone()[0]
            for t in ("notes", "messages", "conversations")
        }

def matching_servers():
    found = []
    for proc in Path("/proc").iterdir():
        if not proc.name.isdigit():
            continue
        try:
            args = [
                x.decode(errors="replace")
                for x in (proc / "cmdline").read_bytes().split(b"\0")
                if x
            ]
            cwd = (proc / "cwd").resolve()
            port = args.index("--port")
            matches = (
                cwd == ROOT
                and "main:app" in args
                and args[port + 1] == "8001"
                and any("uvicorn" in a for a in args)
            )
            if matches:
                found.append(int(proc.name))
        except (OSError, ValueError, IndexError):
            continue
    return found

def port_available():
    with socket.socket() as s:
        return s.connect_ex(("127.0.0.1", 8001)) != 0

def http_check(path):
    with urllib.request.urlopen(
        "http://127.0.0.1:8001" + path,
        timeout=5
    ) as response:
        verify(response.status == 200, path + " HTTP 200")

def run():
    log("===== MY SOUL AI AUTOMATION =====")
    log("BATCH: 171-172")

    main = ROOT / "main.py"
    source = main.read_text()
    ast.parse(source)

    verify(
        "MY_SOUL_AI_CENTRAL_BRAIN_V4_CHAT_V1" in source,
        "Central Brain v4 integration present"
    )

    from main import app
    verify(len(app.routes) == 22, "22 routes registered")

    before = counts()
    log("BEFORE: " + json.dumps(before))

    verify(
        before["notes"] >= 3
        and before["messages"] >= 98
        and before["conversations"] >= 15,
        "Existing records present"
    )

    backup.mkdir(parents=True, exist_ok=False)
    shutil.copy2(main, backup / "main.py")

    with sqlite3.connect(ROOT / "database/mysoul.db") as src:
        with sqlite3.connect(backup / "mysoul.db") as dst:
            src.backup(dst)

    with sqlite3.connect(backup / "mysoul.db") as con:
        verify(
            con.execute("PRAGMA integrity_check").fetchone()[0] == "ok",
            "Database backup verified"
        )

    log("BACKUP: " + str(backup))

    old = matching_servers()
    verify(len(old) <= 1, "At most one project server")

    for pid in old:
        log("STOPPING PROJECT SERVER: " + str(pid))
        os.kill(pid, signal.SIGTERM)

    for _ in range(50):
        if port_available():
            break
        time.sleep(0.2)

    verify(port_available(), "Port 8001 available")

    with (ROOT / "server.log").open("ab") as logfile:
        server = subprocess.Popen(
            [
                sys.executable, "-m", "uvicorn",
                "main:app", "--host", "127.0.0.1",
                "--port", "8001"
            ],
            cwd=ROOT,
            stdout=logfile,
            stderr=subprocess.STDOUT,
            start_new_session=True
        )

    log("NEW SERVER PID: " + str(server.pid))

    for _ in range(30):
        if server.poll() is not None:
            raise RuntimeError("Server exited; inspect server.log")
        try:
            with urllib.request.urlopen(
                "http://127.0.0.1:8001/health",
                timeout=2
            ) as response:
                if response.status == 200:
                    break
        except Exception:
            time.sleep(0.5)
    else:
        raise RuntimeError("Server health timeout")

    log("PASS - Server started successfully")

    for path in (
        "/",
        "/health",
        "/upsc/dashboard",
        "/upsc/progress",
        "/upsc/analytics",
        "/upsc/study-plan",
        "/upsc/daily-schedule"
    ):
        http_check(path)

    verify(
        any(r.path == "/chat" for r in app.routes),
        "Chat route registered"
    )

    after = counts()
    verify(before == after, "Existing record counts unchanged")

    log("AFTER: " + json.dumps(after))
    log("AI API: NOT CALLED BY AUTOMATION")
    log("RESULT: BATCH 171-172 PASSED")
    log("===== AUTOMATION COMPLETE =====")

try:
    run()
except Exception as exc:
    log("AUTOMATION STOPPED: " + repr(exc))
    log("No automatic database restore attempted")
    log("Inspect report and server.log before retrying")
    sys.exit(1)
finally:
    report.write_text("\n".join(lines) + "\n")
    log("REPORT: " + str(report))
