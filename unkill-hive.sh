#!/usr/bin/env bash
# Turn the paper killswitch off. New paper trades are allowed again.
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

"$PY" -m hive unkill --ledger data/ledger.sqlite
printf '%s\n' "Killswitch is OFF. Hive may open new paper trades again."
printf '%s\n' "Those trades are still simulated. Nothing is sent to an exchange."
