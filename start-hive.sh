#!/usr/bin/env bash
# Start Hive on macOS or Linux. Paper trading only. No exchange keys.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"
mkdir -p logs data .hive

MODE="${1:-}"

say() { printf '%s\n' "$*"; }

python_install_help() {
  cat >&2 <<'EOF'
Python 3.11 or newer is not installed, or it is not on your PATH.

Install one of these, then open a new terminal and run ./start-hive.sh again.

  macOS (Homebrew):  brew install python@3.12
  macOS or Windows:  https://www.python.org/downloads/  (use 3.11 or newer)
  Ubuntu/Debian:     sudo apt update && sudo apt install -y python3 python3-venv python3-pip

On Windows, use start-hive.bat instead of this file.
EOF
}

node_install_help() {
  cat >&2 <<'EOF'
Node.js 20 or newer is not installed, or it is too old.

Install one of these, then open a new terminal and run ./start-hive.sh again.

  Download:          https://nodejs.org/  (the 20 LTS or anything newer)
  macOS (Homebrew):  brew install node@20
  Ubuntu/Debian:     curl -fsSL https://deb.nodesource.com/setup_20.x | sudo -E bash -
                     sudo apt install -y nodejs
EOF
}

need_python() {
  local candidate version
  for candidate in python3 python; do
    if command -v "$candidate" >/dev/null 2>&1; then
      if "$candidate" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)' >/dev/null 2>&1; then
        printf '%s\n' "$candidate"
        return 0
      fi
    fi
  done
  python_install_help
  return 1
}

need_node() {
  if ! command -v node >/dev/null 2>&1 || ! command -v npm >/dev/null 2>&1; then
    node_install_help
    return 1
  fi
  local major
  major="$(node -p 'Number(process.versions.node.split(".")[0])')"
  if [[ "$major" -lt 20 ]]; then
    say "This computer has Node $(node -v). Hive needs Node 20 or newer."
    node_install_help
    return 1
  fi
}

PY="$(need_python)"
need_node

if [[ "$MODE" == "--check" ]]; then
  say "Python: $("$PY" --version)"
  say "Node: $(node -v)"
  say "npm: $(npm -v)"
  say "Ready to install Hive."
  exit 0
fi

if [[ "$MODE" == "--dry-run" ]]; then
  cat <<EOF
Would create a Python environment in .venv and install Hive.
Would run npm install in dashboard/ the first time.
Would download public prices:
  $PY -m hive data pull --venue coinbaseexchange --symbols BTC/USD,ETH/USD,SOL/USD --timeframes 1h,4h
Would start, in the background:
  $PY -m hive paper --loop --symbols BTC/USD,ETH/USD,SOL/USD --timeframe 1h --venue coinbaseexchange --ledger data/ledger.sqlite
  $PY -m hive serve --ledger data/ledger.sqlite --cache data/cache --venue coinbaseexchange
  VITE_HIVE_MODE=live npm run dev -- --host 127.0.0.1 --port 5173
Would open http://127.0.0.1:5173
This is paper trading. Hive does not place real orders.
EOF
  exit 0
fi

if [[ "$MODE" != "" ]]; then
  say "Unknown option: $MODE"
  say "Use ./start-hive.sh with no arguments. --check and --dry-run are for testing."
  exit 2
fi

say "Hive is paper trading only. It will not place real orders or ask for an exchange key."

if [[ ! -x .venv/bin/python ]]; then
  if ! "$PY" -m venv .venv; then
    say "Could not create the Python environment."
    say "On Ubuntu/Debian, install it with: sudo apt install -y python3-venv"
    exit 1
  fi
fi
# shellcheck disable=SC1091
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e .

if [[ ! -x dashboard/node_modules/.bin/vite ]]; then
  say "Installing the dashboard (first run only)..."
  (cd dashboard && npm install)
fi

if [[ "${HIVE_SKIP_PULL:-}" != "1" ]]; then
  say "Downloading public Bitcoin, Ethereum, and Solana prices..."
  if ! python -m hive data pull --venue coinbaseexchange --symbols BTC/USD,ETH/USD,SOL/USD --timeframes 1h,4h; then
    say "Could not download prices. Check the internet connection, then run ./start-hive.sh again."
    exit 1
  fi
fi

start_bg() {
  local name="$1"
  shift
  # New session so stop-hive can close the program and anything it starts.
  "$ROOT/.venv/bin/python" -c 'import os,sys; os.setsid(); os.execvp(sys.argv[1], sys.argv[1:])' \
    "$@" >>"$ROOT/logs/${name}.log" 2>&1 &
  echo $! >"$ROOT/.hive/${name}.pid"
}

if [[ "${HIVE_SKIP_PAPER:-}" != "1" ]]; then
  paper_args=(
    "$ROOT/.venv/bin/python" -m hive paper --loop
    --symbols BTC/USD,ETH/USD,SOL/USD
    --timeframe 1h
    --venue coinbaseexchange
    --ledger data/ledger.sqlite
  )
  if [[ -n "${HIVE_MAX_CYCLES:-}" ]]; then
    paper_args+=(--max-cycles "$HIVE_MAX_CYCLES")
  fi
  start_bg paper "${paper_args[@]}"
fi

start_bg serve "$ROOT/.venv/bin/python" -m hive serve \
  --ledger data/ledger.sqlite \
  --cache data/cache \
  --venue coinbaseexchange \
  --host 127.0.0.1 \
  --port 8000

start_bg dashboard bash -c \
  'cd "$1" && export VITE_HIVE_MODE=live && export VITE_HIVE_API_BASE=http://127.0.0.1:8000 && exec npm run dev -- --host 127.0.0.1 --port 5173' \
  bash "$ROOT/dashboard"

wait_http() {
  local url="$1"
  local label="$2"
  local i
  for i in $(seq 1 60); do
    if "$ROOT/.venv/bin/python" -c 'import sys,urllib.request; urllib.request.urlopen(sys.argv[1], timeout=2)' "$url" >/dev/null 2>&1; then
      return 0
    fi
    sleep 1
  done
  say "$label did not start. Look at the log files in the logs folder."
  return 1
}

if ! wait_http "http://127.0.0.1:8000/api/v1/health" "The Hive ledger"; then
  "$ROOT/stop-hive.sh" || true
  exit 1
fi
if ! wait_http "http://127.0.0.1:5173" "The dashboard"; then
  "$ROOT/stop-hive.sh" || true
  exit 1
fi

say ""
say "Hive is running."
say "Dashboard: http://127.0.0.1:5173"
say "This is paper trading. Nothing is sent to an exchange."
say "To pause new trades: ./kill-hive.sh"
say "To stop everything: ./stop-hive.sh"
say "Notes are saved in the logs folder."

if [[ "${HIVE_SKIP_BROWSER:-}" == "1" ]]; then
  exit 0
fi
if command -v xdg-open >/dev/null 2>&1; then
  xdg-open "http://127.0.0.1:5173" >/dev/null 2>&1 || true
elif command -v open >/dev/null 2>&1; then
  open "http://127.0.0.1:5173" >/dev/null 2>&1 || true
else
  say "Open http://127.0.0.1:5173 in your browser."
fi
