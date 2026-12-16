"""Kronos signal generator stays weight 0 and cannot see the next bar."""

from __future__ import annotations

import pandas as pd

from hive.config import mae_config
from hive.engine.backtest import run_backtest
from hive.ledger.store import Store
from hive.paper.journal import apply_decision, ensure_paper_run
from hive.paper.runner import decide_latest
from hive.research.kronos_oos import evidence_supports
from hive.signals.kronos_voter import KronosSignalVoter, kronos_model_available, kronos_vote_record
from signal_generator import Signal, SignalCategory, SignalGenerator, SignalType, execute_buy_trade


def _ohlcv(rows: int, drift: float = 0.001):
    index = pd.date_range("2024-01-01", periods=rows, freq="h", tz="UTC")
    steps = (1.0 + pd.Series(range(rows), dtype=float) * drift).to_numpy()
    close = 100.0 * pd.Series(steps).cumprod().to_numpy()
    opened = pd.Series(close).shift(1).fillna(close[0]).to_numpy()
    return pd.DataFrame(
        {
            "open": opened,
            "high": close * 1.002,
            "low": close * 0.998,
            "close": close,
            "volume": 1_000.0,
        },
        index=index,
    )


def test_execute_buy_trade_routes_nowhere():
    signal = Signal(SignalType.BUY, SignalCategory.COMPOSITE, strength=0.4, confidence=0.7)
    record = execute_buy_trade(signal, symbol="BTC/USD")
    assert record["executed"] is False
    assert record["live_order"] is False
    assert record["routed"] == "log_only"
    assert record["venue"] is None
    label = SignalGenerator().get_consensus_trade_type(
        type("Batch", (), {"consensus_signal": signal})()
    )
    assert label == "BUY"


def test_missing_kronos_model_skips_without_raising():
    assert kronos_model_available() is False
    frame = _ohlcv(40)
    payload = KronosSignalVoter().predict_bar(frame)
    assert payload["weight"] == 0.0
    assert payload["source"] == "causal_drift_fallback"
    assert "confidence=" in payload["note"]
    assert "strength=" in payload["note"]
    assert "stub" in payload["note"]
    assert payload["asof"] == pd.Timestamp(frame.index[-1]).isoformat()


def test_signal_uses_only_the_completed_bar():
    frame = _ohlcv(50)
    voter = KronosSignalVoter()
    history = frame.iloc[:40]
    original = voter.predict_bar(history)
    mutated = frame.copy()
    mutated.loc[mutated.index[40] :, "close"] = mutated.loc[mutated.index[40] :, "close"] * 5
    mutated.loc[mutated.index[40] :, "open"] = mutated.loc[mutated.index[40] :, "open"] * 5
    again = voter.predict_bar(mutated.iloc[:40])
    assert again["note"] == original["note"]
    assert again["direction"] == original["direction"]
    assert again["asof"] == pd.Timestamp(history.index[-1]).isoformat()
    short = voter.predict_bar(frame.iloc[:5])
    assert short["direction"] == "flat"
    assert "insufficient history" in short["note"]


def test_logged_votes_stay_weight_zero_and_do_not_change_pnl():
    frame = _ohlcv(90)
    cfg = mae_config(
        market="crypto",
        whole_units=False,
        timeframe="1h",
        symbol="BTC/USD",
        ema_fast=8,
        ema_slow=20,
    )
    plain = run_backtest(frame, cfg)
    logged = run_backtest(frame, mae_config(
        market="crypto",
        whole_units=False,
        timeframe="1h",
        symbol="BTC/USD",
        ema_fast=8,
        ema_slow=20,
        record_votes=True,
        kronos_model=KronosSignalVoter(),
    ))
    assert [trade["pnl"] for trade in plain.trades] == [trade["pnl"] for trade in logged.trades]
    votes = [vote for vote in logged.votes if vote["voter"] == "kronos"]
    assert votes
    assert all(vote["weight"] == 0.0 and vote["participates"] is False for vote in votes)
    assert "consensus=" in votes[-1]["reason"]


def test_paper_decision_logs_kronos_without_a_live_order(tmp_path):
    frame = _ohlcv(40)
    cfg = mae_config(
        market="crypto",
        whole_units=False,
        timeframe="1h",
        symbol="BTC/USD",
        ema_fast=8,
        ema_slow=20,
        killswitch=True,
    )
    decision = decide_latest(frame, cfg, 100_000.0, None)
    assert decision["action"] == "flat"
    assert decision["live_order"] is False
    kronos = next(row for row in decision["votes"] if row["voter"] == "kronos")
    assert kronos["weight"] == 0.0
    assert "weight 0" in kronos["reason"]
    store = Store(tmp_path / "ledger.sqlite")
    run_id = ensure_paper_run(store, timeframe="1h", venue="coinbaseexchange", symbol="BTC/USD", cash=100_000.0)
    apply_decision(
        store, run_id, decision, frame,
        symbol="BTC/USD", cash=100_000.0, book=None, now=None, halted=False, killswitch=True,
    )
    saved = [row for row in store.latest_votes(run_id) if row["voter"] == "kronos"]
    assert saved
    assert saved[0]["weight"] == 0
    assert saved[0]["participates"] == 0
    assert "confidence=" in saved[0]["reason"] or "insufficient" in saved[0]["reason"]
    store.close()


def test_weight_proposal_is_not_supported_by_a_sparse_win():
    strong = {
        "signal_trades": 40,
        "signal_total_return": 0.2,
        "baseline_total_return": 0.05,
        "slice_buy_hold_price_return": 0.04,
    }
    weak = {
        "signal_trades": 4,
        "signal_total_return": 0.5,
        "baseline_total_return": 0.0,
        "slice_buy_hold_price_return": 0.0,
    }
    assert evidence_supports(strong, strong)[0] is True
    assert evidence_supports(strong, weak)[0] is False
    record = kronos_vote_record(_ohlcv(8))
    assert record["weight"] == 0.0
    assert record["long"] is False


def test_example_defaults_are_usd_pairs():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    for name in ("example_signals.py", "SIGNALS.md", "example_indicators.py", "example_backtest.py"):
        text = (root / name).read_text(encoding="utf-8")
        assert "USDT" not in text
        assert "binance" not in text.lower()
