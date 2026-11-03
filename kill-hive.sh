#!/usr/bin/env bash
# Turn on the paper killswitch. Hive keeps running, but it will not open new trades.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

if [[ -x .venv/bin/python ]]; then
  PY=".venv/bin/python"
elif command -v python3 >/dev/null 2>&1; then
  PY="python3"
else
  printf '%s\n' "Python was not found. Run ./start-hive.sh once, then try this again."
  exit 1
fi

"$PY" -m hive kill --ledger data/ledger.sqlite
printf '%s\n' "Killswitch is ON. Hive will not open new paper trades."
printf '%s\n' "It can still close a trade it already has. Nothing is sent to an exchange."
printf '%s\n' "To allow new trades again, run ./unkill-hive.sh"
