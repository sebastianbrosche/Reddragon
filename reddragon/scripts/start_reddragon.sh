#!/bin/bash
# Start Reddragon locally, rebuild the Adventurer Guild if needed, and open tunnels.
set -e
ROOT=/workspace/reddragon
export PATH="$ROOT/venv/bin:$PATH"

if [ ! -x "$ROOT/venv/bin/evennia" ]; then
  python3 -m venv "$ROOT/venv"
  "$ROOT/venv/bin/pip" install -U pip evennia
fi

cd "$ROOT/game"
if [ ! -f server/evennia.db3 ]; then
  export EVENNIA_SUPERUSER_USERNAME=sebastian
  if [ -z "$EVENNIA_SUPERUSER_PASSWORD" ] && [ -f "$ROOT/.wizard_pw" ]; then
    export EVENNIA_SUPERUSER_PASSWORD="$(cat "$ROOT/.wizard_pw")"
  fi
  evennia migrate --noinput
fi

evennia start || true
sleep 3
evennia shell < "$ROOT/scripts/import_world.py"

mkdir -p "$ROOT/logs"
if ! pgrep -f 'tcp@a.pinggy.io' >/dev/null; then
  setsid nohup ssh -p 443 -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null \
    -o ServerAliveInterval=30 -o ExitOnForwardFailure=yes \
    -i "$ROOT/.ssh/tunnel_key" -R0:localhost:4000 tcp@a.pinggy.io \
    > "$ROOT/logs/tunnel.log" 2>&1 < /dev/null &
fi
if ! pgrep -f 'cloudflared tunnel' >/dev/null; then
  setsid nohup "$ROOT/bin/cloudflared" tunnel --protocol http2 --url http://localhost:4001 --no-autoupdate \
    > "$ROOT/logs/web_tunnel.log" 2>&1 < /dev/null &
fi
echo "Reddragon is starting. Telnet is localhost:4000. Public address is in logs/tunnel.log."
