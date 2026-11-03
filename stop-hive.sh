#!/usr/bin/env bash
# Stop the Hive programs started by start-hive.sh. The paper ledger is kept.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

stop_one() {
  local pidfile="$1"
  local pid
  if [[ ! -f "$pidfile" ]]; then
    return 0
  fi
  pid="$(cat "$pidfile" 2>/dev/null || true)"
  if [[ -n "${pid}" ]]; then
    kill -- "-${pid}" >/dev/null 2>&1 || kill "${pid}" >/dev/null 2>&1 || true
    sleep 0.3
    kill -9 -- "-${pid}" >/dev/null 2>&1 || kill -9 "${pid}" >/dev/null 2>&1 || true
  fi
  rm -f "$pidfile"
}

stop_one "$ROOT/.hive/paper.pid"
stop_one "$ROOT/.hive/serve.pid"
stop_one "$ROOT/.hive/dashboard.pid"
printf '%s\n' "Hive has stopped. Your paper ledger is still in data/ledger.sqlite."
printf '%s\n' "Start it again with ./start-hive.sh"
