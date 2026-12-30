#!/usr/bin/env bash
set -euo pipefail

PROXY_PID_FILE="/tmp/holm_web_proxy.pid"
UPLINK_PID_FILE="/tmp/holm_web_uplink.pid"
LOG_DIR="/workspace/reddragon/logs"
PROXY_LOG="$LOG_DIR/webclient_proxy.log"
UPLINK_LOG="$LOG_DIR/webclient_uplink.log"
PYTHON_BIN="/workspace/reddragon/venv/bin/python"
PROXY_SCRIPT="/workspace/reddragon/tools/webclient_proxy.py"
UPLINK_SCRIPT="/workspace/reddragon/tools/holm_uplink.py"
PUBLIC_URL="https://holm.hotrock.no"

mkdir -p "$LOG_DIR"

is_running() {
  local pf="$1"
  if [[ -f "$pf" ]]; then
    local pid
    pid="$(cat "$pf" 2>/dev/null || true)"
    if [[ -n "$pid" ]] && kill -0 "$pid" 2>/dev/null; then
      return 0
    fi
  fi
  return 1
}

stop_one() {
  local pf="$1"
  local label="$2"
  if is_running "$pf"; then
    local pid
    pid="$(cat "$pf")"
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
    rm -f "$pf"
    echo "Stopped $label (PID $pid)."
  else
    rm -f "$pf"
    echo "$label is not running."
  fi
}

cmd="${1:-start}"

case "$cmd" in
  start)
    if is_running "$PROXY_PID_FILE"; then
      echo "HOLM webclient proxy already running (PID $(cat "$PROXY_PID_FILE"))."
    else
      rm -f "$PROXY_PID_FILE"
      nohup "$PYTHON_BIN" "$PROXY_SCRIPT" >> "$PROXY_LOG" 2>&1 < /dev/null &
      echo $! > "$PROXY_PID_FILE"
      sleep 1
      if is_running "$PROXY_PID_FILE"; then
        echo "Started HOLM webclient proxy (PID $(cat "$PROXY_PID_FILE"))."
      else
        echo "Failed to start HOLM webclient proxy. Check $PROXY_LOG." >&2
        exit 1
      fi
    fi

    if is_running "$UPLINK_PID_FILE"; then
      echo "HOLM Cloudflare uplink already running (PID $(cat "$UPLINK_PID_FILE"))."
    else
      rm -f "$UPLINK_PID_FILE"
      nohup "$PYTHON_BIN" "$UPLINK_SCRIPT" >> "$UPLINK_LOG" 2>&1 < /dev/null &
      echo $! > "$UPLINK_PID_FILE"
      sleep 2
      if is_running "$UPLINK_PID_FILE"; then
        echo "Started HOLM Cloudflare uplink (PID $(cat "$UPLINK_PID_FILE"))."
      else
        echo "Failed to start HOLM Cloudflare uplink. Check $UPLINK_LOG." >&2
        exit 1
      fi
    fi
    echo "Live URL: $PUBLIC_URL"
    ;;
  stop)
    stop_one "$UPLINK_PID_FILE" "HOLM Cloudflare uplink"
    stop_one "$PROXY_PID_FILE" "HOLM webclient proxy"
    ;;
  restart)
    "$0" stop
    "$0" start
    ;;
  status)
    rc=0
    if is_running "$PROXY_PID_FILE"; then
      echo "HOLM webclient proxy: RUNNING (PID $(cat "$PROXY_PID_FILE"))"
    else
      echo "HOLM webclient proxy: STOPPED"
      rc=1
    fi
    if is_running "$UPLINK_PID_FILE"; then
      echo "HOLM Cloudflare uplink: RUNNING (PID $(cat "$UPLINK_PID_FILE"))"
    else
      echo "HOLM Cloudflare uplink: STOPPED"
      rc=1
    fi
    echo "Public URL: $PUBLIC_URL"
    exit $rc
    ;;
  *)
    echo "Usage: $0 {start|stop|restart|status}" >&2
    exit 2
    ;;
esac
