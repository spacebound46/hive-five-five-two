"""Windows install fixes: Coinbase bar sizes, Python choice, a second start."""

import os
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pandas as pd
import pytest

from hive.cli import main
from hive.data.ccxt_feed import default_timeframes, filter_timeframes, pull_candles
from hive.runtime import choose_python

ROOT = Path(__file__).resolve().parents[1]


def test_python_preference_skips_3_15():
    assert choose_python([(3, 15), (3, 14), (3, 13), (3, 11)]) == (3, 13)
    assert choose_python([(3, 15), (3, 12)]) == (3, 12)
    assert choose_python([(3, 15), (3, 11)]) == (3, 11)
    assert choose_python([(3, 15), (3, 14)]) == (3, 14)
    assert choose_python([(3, 15)]) is None
    assert choose_python([]) is None


def test_coinbase_exchange_rejects_4h_and_defaults_to_supported_bars():
    usable, skipped = filter_timeframes("coinbaseexchange", ["1h", "4h", "1d"])
    assert usable == ["1h", "1d"]
    assert skipped == ["4h"]
    assert default_timeframes("coinbaseexchange") == ("1h", "6h", "1d")
    assert "4h" not in default_timeframes("coinbaseexchange")
    assert "4h" in default_timeframes("kraken")


def _hourly_frame():
    index = pd.date_range("2024-01-01", periods=5, freq="h", tz="UTC")
    return pd.DataFrame(
        {
            "open": [1, 2, 3, 4, 5],
            "high": [2, 3, 4, 5, 6],
            "low": [1, 1, 2, 3, 4],
            "close": [1.5, 2.5, 3.5, 4.5, 5.5],
            "volume": [10, 10, 10, 10, 10],
        },
        index=index,
    )


def test_pull_keeps_going_when_one_timeframe_fails(tmp_path, monkeypatch):
    calls = []

    def fetch(venue, symbol, timeframe, exchange=None):
        calls.append(timeframe)
        if timeframe == "6h":
            raise RuntimeError("Unsupported granularity")
        return _hourly_frame()

    report = pull_candles(
        "coinbaseexchange",
        ["BTC/USD"],
        ["1h", "4h", "6h"],
        tmp_path,
        fetch=fetch,
    )
    assert calls == ["1h", "6h"]
    assert [row["timeframe"] for row in report["written"]] == ["1h"]
    reasons = " ".join(item["error"] for item in report["errors"])
    assert "4h" in reasons or "does not offer 4h" in reasons
    assert "Unsupported granularity" in reasons
    only_four = pull_candles("coinbaseexchange", ["BTC/USD"], ["4h"], tmp_path / "only4h", fetch=fetch)
    assert only_four["written"] == []
    assert only_four["errors"]

    def fake_pull(venue, symbols, timeframes, cache, exchange=None, fetch=None):
        return report

    monkeypatch.setattr("hive.data.ccxt_feed.pull_candles", fake_pull)
    code = main(
        [
            "data",
            "pull",
            "--venue",
            "coinbaseexchange",
            "--symbols",
            "BTC/USD",
            "--timeframes",
            "1h,4h",
            "--cache",
            str(tmp_path / "cache"),
        ]
    )
    assert code == 0


def test_pull_with_nothing_saved_fails(monkeypatch, capsys):
    monkeypatch.setattr(
        "hive.data.ccxt_feed.pull_candles",
        lambda *args, **kwargs: {"written": [], "errors": [{"symbol": None, "timeframe": "4h", "error": "no"}]},
    )
    code = main(["data", "pull", "--venue", "coinbaseexchange", "--symbols", "BTC/USD", "--timeframes", "4h"])
    assert code == 2
    assert "no candles were saved" in capsys.readouterr().out


def test_second_start_opens_the_dashboard_instead_of_reinstalling():
    import socket

    probe = socket.socket()
    probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        probe.bind(("127.0.0.1", 8000))
    except OSError:
        pytest.skip("port 8000 is already in use")
    finally:
        probe.close()

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            body = b'{"ok":true}'
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *_args):
            return

    server = HTTPServer(("127.0.0.1", 8000), Handler)
    server.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    pid_dir = ROOT / ".hive"
    pid_dir.mkdir(exist_ok=True)
    pid_file = pid_dir / "serve.pid"
    pid_file.write_text(str(os.getpid()), encoding="utf-8")
    try:
        import subprocess

        result = subprocess.run(
            ["bash", "start-hive.sh"],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=False,
            env={**os.environ, "HIVE_SKIP_BROWSER": "1"},
        )
        assert result.returncode == 0, result.stderr
        assert "already running" in result.stdout
        assert "Downloading" not in result.stdout
    finally:
        server.shutdown()
        pid_file.unlink(missing_ok=True)


def test_launcher_files_mention_the_windows_fixes():
    ps1 = (ROOT / "start-hive.ps1").read_text(encoding="utf-8")
    shortcut = (ROOT / "install-shortcut.ps1").read_text(encoding="utf-8")
    bat = (ROOT / "start-hive.bat").read_text(encoding="utf-8")
    assert "3.13" in ps1 and "3.12" in ps1 and "3.11" in ps1
    assert "uv python find" in ps1
    assert "1h,6h,1d" in ps1
    assert "1h,4h" not in ps1
    assert "Test-HiveProcessAlive" in ps1
    assert "Get-HiveLogPath" in ps1
    assert "GetFolderPath('Desktop')" in shortcut
    assert "GetFolderPath('Programs')" in shortcut
    assert "start-hive.bat" in shortcut
    assert "stop-hive.bat" in shortcut
    assert "WorkingDirectory" in shortcut
    assert "pause" in bat.lower()
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert 'requires-python = ">=3.11,<3.15"' in pyproject
