#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail

cd "$HOME/my-soul-ai"
mkdir -p reports automation

ROOT="$PWD"
PIDFILE="$ROOT/automation/night_safe.pid"
LOGFILE="$ROOT/reports/night_safe.log"
LOCKFILE="$ROOT/automation/night.lock"
PYTHON="$ROOT/venv/bin/python"
RUNNER="$ROOT/automation/night_runner.py"

# Serialize launchers and reject an active night run.
exec 9>"$ROOT/automation/night_launch.lock"

if ! flock -n 9; then
    echo "STOP - Another launcher is starting"
    exit 1
fi

if ! flock -n "$LOCKFILE" -c true; then
    echo "STOP - Night runner already active"
    exit 1
fi

if [ -f "$PIDFILE" ]; then
    OLD_PID="$(cat "$PIDFILE")"
    if [[ "$OLD_PID" =~ ^[0-9]+$ ]] &&
       kill -0 "$OLD_PID" 2>/dev/null; then
        echo "STOP - Previous process still exists: $OLD_PID"
        exit 1
    fi
    rm -f "$PIDFILE"
fi

if command -v termux-wake-lock >/dev/null 2>&1; then
    termux-wake-lock
    echo "WAKE LOCK: requested"
fi

nohup bash -c '
    ROOT="$1"
    PYTHON="$2"
    RUNNER="$3"
    PIDFILE="$4"

    cd "$ROOT"

    cleanup() {
        if command -v termux-wake-unlock >/dev/null 2>&1; then
            termux-wake-unlock || true
        fi
        rm -f "$PIDFILE"
    }

    trap cleanup EXIT

    "$PYTHON" "$RUNNER"
' bash "$ROOT" "$PYTHON" "$RUNNER" "$PIDFILE" \
    >> "$LOGFILE" 2>&1 < /dev/null &

PID=$!
echo "$PID" > "$PIDFILE"

# Release launcher lock; runner has its own execution lock.
flock -u 9

echo "NIGHT SAFE LAUNCHER STARTED"
echo "PID: $PID"
echo "LOG: $LOGFILE"
echo "APPROVED TASKS ONLY"
