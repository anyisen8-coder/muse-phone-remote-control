#!/bin/bash
# Watchdog: keep the ADB-over-Tailscale tunnel and device connection alive.
# - Restarts the TCP forwarder (~/workspace/adb-tunnel.py) if it died.
# - Reconnects adb to the phone if localhost:15555 drops off.
# Runs every 5 minutes via cron; silent on success.
# Usage: PHONE_IP=<phone Tailscale IP> bash adb-watchdog.sh
PHONE_IP="${PHONE_IP:?set PHONE_IP to the phone Tailscale IP}"
ADB="${ADB:-$HOME/platform-tools/adb}"

if ! pgrep -f "adb-tunnel.py ${PHONE_IP}" >/dev/null 2>&1; then
  nohup python3 "$(dirname "$0")/adb-tunnel.py" ${PHONE_IP} 5555 15555 >> "/tmp/adb-tunnel.log" 2>&1 &
  sleep 2
fi

if ! "$ADB" devices 2>/dev/null | grep -q "localhost:15555.*device"; then
  "$ADB" connect localhost:15555 >/dev/null 2>&1
fi
