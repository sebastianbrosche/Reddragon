#!/usr/bin/env bash
set -euo pipefail

PID_FILE="/tmp/holm_live_bots.pid"
LOG_DIR="/workspace/reddragon/logs"
LOG_FILE="$LOG_DIR/live_bots.log"
AUDIT_FILE="$LOG_DIR/live_bots_audit.log"
PYTHON_BIN="/workspace/reddragon/venv/bin/python"
BOT_SCRIPT="/workspace/reddragon/tools/live_bots.py"

mkdir -p "$LOG_DIR"

is_running() {
  if [[ -f "$PID_FILE" ]]; then
    local pid
    pid="$(cat "$PID_FILE" 2>/dev/null || true)"
    if [[ -n "$pid" ]] && kill -0 "$pid" 2>/dev/null; then
      return 0
    fi
  fi
  return 1
}

cmd="${1:-start}"

case "$cmd" in
  start)
    if is_running; then
      echo "HOLM live playbots already running (PID $(cat "$PID_FILE"))."
      exit 0
    fi
    rm -f "$PID_FILE"
    nohup "$PYTHON_BIN" "$BOT_SCRIPT" >> "$LOG_FILE" 2>&1 < /dev/null &
    pid=$!
    echo "$pid" > "$PID_FILE"
    sleep 1
    if kill -0 "$pid" 2>/dev/null; then
      echo "Started HOLM live playbots daemon (PID $pid)."
      echo "Logs: $LOG_FILE | Audit: $AUDIT_FILE"
    else
      echo "Failed to start HOLM live playbots daemon. Check $LOG_FILE." >&2
      rm -f "$PID_FILE"
      exit 1
    fi
    ;;
  stop)
    if is_running; then
      pid="$(cat "$PID_FILE")"
      kill "$pid" 2>/dev/null || true
      for _ in 1 2 3 4 5; do
        if ! kill -0 "$pid" 2>/dev/null; then
          break
        fi
        sleep 1
      done
      if kill -0 "$pid" 2>/dev/null; then
        kill -9 "$pid" 2>/dev/null || true
      fi
      rm -f "$PID_FILE"
      echo "Stopped HOLM live playbots daemon (PID $pid)."
    else
      rm -f "$PID_FILE"
      echo "HOLM live playbots daemon is not running."
    fi
    ;;
  restart)
    "$0" stop
    "$0" start
    ;;
  status)
    if is_running; then
      echo "HOLM live playbots daemon is RUNNING (PID $(cat "$PID_FILE"))."
      exit 0
    else
      echo "HOLM live playbots daemon is STOPPED."
      exit 1
    fi
    ;;
  *)
    echo "Usage: $0 {start|stop|restart|status}" >&2
    exit 2
    ;;
esac
