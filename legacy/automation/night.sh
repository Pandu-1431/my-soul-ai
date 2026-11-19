#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail

cd "$HOME/my-soul-ai"
mkdir -p reports automation

PIDFILE="automation/night.pid"
LOGFILE="reports/night_background.log"

if [ -f "$PIDFILE" ]; then
    OLD_PID="$(cat "$PIDFILE")"
    if kill -0 "$OLD_PID" 2>/dev/null; then
        echo "STOP - Night automation already running: $OLD_PID"
        exit 1
    fi
    rm -f "$PIDFILE"
fi

nohup "$PWD/venv/bin/python" \
    automation/night_runner.py \
    >> "$LOGFILE" 2>&1 < /dev/null &

PID=$!
echo "$PID" > "$PIDFILE"

echo "NIGHT AUTOMATION STARTED"
echo "PID: $PID"
echo "LOG: $LOGFILE"
echo "NOTE: Only approved verification runs"
