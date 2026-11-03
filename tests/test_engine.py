"""Execution rules: next-bar fills, one slippage, stops, and no look-ahead."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from hive.config import mae_config, manus_config, validate_risk_fraction
from hive.data.ohlcv import bars_per_year, load_ohlcv
from hive.engine.backtest import _ratchet, run_backtest, run_prepared
from hive.engine.backtest import Position
from hive.engine.sizing import size_position
from hive.engine.walkforward import select_stop, walk_forward
from hive.phase1 import PRIMARY, PUBLISHED_QQQ
from hive.signals.prepare import prepare
from hive.signals.stubs import NullGrok, NullKronos

ROOT = Path(__file__).resolve().parents[1]


def _frame(rows, start="2024-01-01"):
    index = pd.date_range(start, periods=len(rows), freq="h", tz="UTC")
    frame = pd.DataFrame(rows, index=index)
    for column in ("entry_ok", "exit_ok"):
        if column not in frame:
            frame[column] = False
    if "atr" not in frame:
        frame["atr"] = 1.0
    if "exit_reason" not in frame:
        frame["exit_reason"] = ""
    return frame


def _bar(**kwargs):
    base = {"open": 100.0, "high": 101.0, "low": 99.0, "close": 100.0, "volume": 1000.0, "atr": 10.0}
    base.update(kwargs)
    return base


def test_risk_fraction_is_bounded():
    assert validate_risk_fraction(0.005) == 0.005
    assert validate_risk_fraction(0.01) == 0.01
    with pytest.raises(ValueError):
        validate_risk_fraction(0.02)
    with pytest.raises(ValueError):
        mae_config(risk_fraction=0.001)


def test_fill_is_next_open_and_slippage_is_counted_once():
    frame = _frame(
        [
            _bar(close=50.0, entry_ok=True, atr=10.0),
            _bar(open=80.0, high=81.0, low=79.0, close=80.0, exit_ok=True, exit_reason="signal"),
            _bar(open=90.0, high=91.0, low=89.0, close=90.0),
        ]
    )
    cfg = mae_config(
        market="crypto",
        whole_units=False,
        trail=False,
        max_hold=None,
        daily_loss_halt=None,
        check_stop_on_entry=False,
        close_at_end=False,
        timeframe="1h",
    )
    result = run_prepared(frame, cfg)
    assert len(result.trades) == 1
    trade = result.trades[0]
    entry = 80.0 * (1.0 + cfg.slippage)
    exit_px = 90.0 * (1.0 - cfg.slippage)
    assert trade["entry_price"] == pytest.approx(entry)
    assert trade["exit_price"] == pytest.approx(exit_px)
    assert trade["entry_price"] != pytest.approx(50.0)
    fee_in = trade["qty"] * entry * cfg.commission
    fee_out = trade["qty"] * exit_px * cfg.commission
    cash_change = -trade["qty"] * entry - fee_in + trade["qty"] * exit_px - fee_out
    assert trade["pnl"] == pytest.approx(cash_change)
    # A second slippage deduction would move cash by another qty*raw*slip.
    double_counted = cash_change - trade["qty"] * 80.0 * cfg.slippage - trade["qty"] * 90.0 * cfg.slippage
    assert result.metrics["final_equity"] != pytest.approx(cfg.cash + double_counted)


def test_stop_is_checked_on_the_entry_bar_and_never_loosens():
    frame = _frame(
        [
            _bar(entry_ok=True, atr=10.0),
            _bar(open=100.0, high=101.0, low=70.0, close=100.0, atr=10.0),
            _bar(),
        ]
    )
    cfg = mae_config(
        market="crypto",
        whole_units=False,
        trail=False,
        max_hold=None,
        daily_loss_halt=None,
        close_at_end=False,
        timeframe="1h",
    )
    hit = run_prepared(frame, cfg)
    assert hit.trades[0]["reason"] == "stop"
    assert hit.trades[0]["bars_held"] == 0
    skipped = run_prepared(frame, mae_config(
        market="crypto", whole_units=False, trail=False, max_hold=None,
        daily_loss_halt=None, close_at_end=True, check_stop_on_entry=False, timeframe="1h",
    ))
    assert skipped.trades[0]["reason"] == "end"
    position = Position(
        qty=1, entry_price=100, entry_time=frame.index[0], entry_index=0,
        stop=100.0, target=None, stop_dist=10.0, peak_high=110.0, entry_fee=0.0,
    )
    _ratchet(position, pd.Series({"high": 105.0, "atr": 20.0}), cfg)
    assert position.stop == pytest.approx(100.0)
    assert position.peak_high == pytest.approx(110.0)


def test_stop_out_loss_stays_near_the_risk_budget():
    frame = _frame(
        [
            _bar(entry_ok=True, atr=10.0),
            _bar(open=100.0, high=100.0, low=70.0, close=100.0, atr=10.0),
            _bar(),
        ]
    )
    cfg = mae_config(
        market="crypto", cash=100_000, risk_fraction=0.005, whole_units=False,
        trail=False, max_hold=None, daily_loss_halt=None, close_at_end=False, timeframe="1h",
    )
    result = run_prepared(frame, cfg)
    loss = result.trades[0]["pnl"] / cfg.cash
    assert -0.0055 < loss < -0.004


def test_trailing_stop_uses_the_ratchet_not_a_lower_one():
    frame = _frame(
        [
            _bar(entry_ok=True, atr=5.0, open=100, high=100, low=100, close=100),
            _bar(open=100.0, high=110.0, low=99.0, close=108.0, atr=5.0),
            _bar(open=105.0, high=106.0, low=95.0, close=96.0, atr=5.0),
            _bar(),
        ]
    )
    cfg = mae_config(
        market="crypto", whole_units=False, max_hold=None, daily_loss_halt=None,
        close_at_end=False, timeframe="1h", stop_atr=2.0,
    )
    result = run_prepared(frame, cfg)
    assert result.trades[0]["reason"] == "stop"
    assert result.trades[0]["exit_price"] == pytest.approx(100.0 * (1.0 - cfg.slippage))


def test_time_exit_and_killswitch_and_daily_halt():
    bars = [
        _bar(entry_ok=True, atr=10.0, low=99, high=101),
        _bar(low=99, high=101, atr=10),
        _bar(low=99, high=101, atr=10),
        _bar(open=101, low=100, high=102, close=101, atr=10),
    ]
    cfg = mae_config(
        market="crypto", whole_units=False, trail=False, max_hold=2,
        daily_loss_halt=None, close_at_end=False, check_stop_on_entry=True, timeframe="1h",
    )
    timed = run_prepared(_frame(bars), cfg)
    assert timed.trades[0]["reason"] == "time"
    assert timed.trades[0]["bars_held"] == 2
    blocked = run_prepared(_frame([
        _bar(entry_ok=True, atr=10),
        _bar(low=99, high=102),
        _bar(),
    ]), mae_config(market="crypto", whole_units=False, killswitch=True, trail=False,
                   max_hold=None, daily_loss_halt=None, close_at_end=False, timeframe="1h"))
    assert blocked.trades == []
    assert blocked.risk_events[0]["kind"] == "killswitch"

    halt_rows = [
        _bar(entry_ok=True, atr=1.0, open=100, high=101, low=99.5, close=100),
        _bar(open=100, high=101, low=99.5, close=100, atr=1),
        _bar(open=80, high=81, low=79, close=80, atr=1, entry_ok=True),
        _bar(open=80, high=81, low=79, close=80, atr=1, entry_ok=True),
        _bar(open=80, high=81, low=79, close=80, atr=1, entry_ok=True),
    ]
    index = pd.to_datetime(
        ["2024-01-01 00:00", "2024-01-01 01:00", "2024-01-01 02:00", "2024-01-01 03:00", "2024-01-02 00:00"],
        utc=True,
    )
    halt_frame = _frame(halt_rows)
    halt_frame.index = index
    halted = run_prepared(halt_frame, mae_config(
        market="crypto", whole_units=False, trail=False, max_hold=None,
        stop_atr=2.0, daily_loss_halt=0.03, close_at_end=False, timeframe="1h",
    ))
    kinds = [event["kind"] for event in halted.risk_events]
    assert "daily_loss_halt" in kinds
    assert any(trade["reason"] == "gap_stop" for trade in halted.trades)
    assert halted.open_position is not None
    assert halted.open_position["entry_time"].startswith("2024-01-02")


def test_signals_do_not_change_when_the_future_is_removed_or_rewritten():
    rng = np.random.default_rng(7)
    n = 360
    returns = rng.normal(0.0004, 0.01, n)
    close = 100 * np.exp(np.cumsum(returns))
    open_ = np.r_[close[0], close[:-1]]
    high = np.maximum(open_, close) * 1.002
    low = np.minimum(open_, close) * 0.998
    volume = rng.uniform(100, 1000, n)
    index = pd.date_range("2024-01-01", periods=n, freq="h", tz="UTC")
    frame = pd.DataFrame(
        {"open": open_, "high": high, "low": low, "close": close, "volume": volume}, index=index
    )
    cfg = mae_config(market="crypto", whole_units=False, timeframe="1h", ema_fast=20, ema_slow=50)
    full = prepare(frame, cfg)
    cut = 240
    truncated = prepare(frame.iloc[:cut], cfg)
    mutated = frame.copy()
    mutated.iloc[cut:, mutated.columns.get_indexer(["open", "high", "low", "close"])] *= 3
    shifted = prepare(mutated, cfg)
    columns = ["entry_ok", "exit_ok", "agreement", "ema_fast", "rsi", "atr", "roc"]
    for column in columns:
        pd.testing.assert_series_equal(
            full[column].iloc[:cut], truncated[column], check_names=False, check_freq=False
        )
        pd.testing.assert_series_equal(
            full[column].iloc[:cut], shifted[column].iloc[:cut], check_names=False, check_freq=False
        )


def test_kronos_is_walk_forward_and_weightless():
    class Recorder:
        def __init__(self):
            self.seen = []

        def predict_bar(self, history):
            self.seen.append(history.index[-1])
            return {
                "direction": "short",
                "strength": 1.0,
                "note": "probe",
                "asof": pd.Timestamp(history.index[-1]).isoformat(),
                "bars": len(history),
            }

    frame = _frame([_bar(entry_ok=(i == 0), atr=5, low=99, high=101) for i in range(6)])
    cfg = mae_config(
        market="crypto", whole_units=False, trail=False, max_hold=None,
        daily_loss_halt=None, close_at_end=True, timeframe="1h", record_votes=True,
    )
    plain = run_prepared(frame, cfg)
    recorder = Recorder()
    probed = run_prepared(frame, mae_config(
        market="crypto", whole_units=False, trail=False, max_hold=None,
        daily_loss_halt=None, close_at_end=True, timeframe="1h", record_votes=True,
        kronos_model=recorder,
    ))
    assert recorder.seen
    assert max(recorder.seen) < frame.index[-1]
    assert [trade["pnl"] for trade in plain.trades] == [trade["pnl"] for trade in probed.trades]
    kronos_votes = [vote for vote in probed.votes if vote["voter"] == "kronos"]
    assert kronos_votes
    assert all(vote["weight"] == 0 and vote["participates"] is False for vote in kronos_votes)
    assert NullKronos().predict_bar(frame)["direction"] == "flat"
    assert "weight 0" in NullGrok().assess(frame)["note"]


def test_consensus_threshold_and_zero_weight_do_not_invent_entries():
    from hive.signals.consensus import consensus, make_vote

    votes = [
        make_vote("trend", "long", 1, 1, "up"),
        make_vote("momentum", "long", 1, 1, "up"),
        make_vote("breakout_volume", "flat", 1, 0, "no"),
        make_vote("kronos", "long", 0, 1, "ignored"),
    ]
    agreed = consensus(votes, 0.6)
    assert agreed.direction == "long"
    assert agreed.agreement == pytest.approx(2 / 3)
    assert consensus(votes, 0.9).direction == "flat"
    one = [
        make_vote("trend", "long", 1, 1, "up"),
        make_vote("momentum", "flat", 1, 0, "no"),
        make_vote("breakout_volume", "flat", 1, 0, "no"),
    ]
    assert consensus(one, 0.6).direction == "flat"


def test_walk_forward_selects_from_training_scores_only():
    chosen, note = select_stop(
        {
            1.5: {"sharpe": 0.2, "trades": 10},
            2.0: {"sharpe": 0.9, "trades": 4},
            2.5: {"sharpe": 1.5, "trades": 1},
            3.0: {"sharpe": None, "trades": 12},
        }
    )
    assert chosen == 2.0
    assert "train" in note
    fallback, fallback_note = select_stop({1.5: {"sharpe": 1.0, "trades": 0}})
    assert fallback == 2.0
    assert "default" in fallback_note
    rng = np.random.default_rng(1)
    n = 160
    close = 50 + np.cumsum(rng.normal(0.05, 0.4, n))
    frame = pd.DataFrame(
        {
            "open": close,
            "high": close + 0.5,
            "low": close - 0.5,
            "close": close,
            "volume": np.full(n, 1_000.0),
        },
        index=pd.date_range("2024-01-01", periods=n, freq="h", tz="UTC"),
    )
    report = walk_forward(
        frame,
        mae_config(market="crypto", whole_units=False, timeframe="1h", ema_fast=8, ema_slow=20, symbol="TEST"),
        stops=(1.5, 2.0),
        rolling=True,
    )
    assert report["selection_inputs"] == "train_grid_only"
    grid = {float(key): value for key, value in report["train_grid"].items()}
    assert report["chosen_stop"] == select_stop(grid, default=2.0)[0]
    assert "test" in report and "validation" in report


def test_published_qqq_base_case_matches():
    frame = load_ohlcv(ROOT / PRIMARY)
    result = run_backtest(frame, manus_config(symbol="QQQ", timeframe="1h", market="equity"))
    for key, published in PUBLISHED_QQQ.items():
        assert result.metrics[key] == pytest.approx(published, rel=1e-9, abs=1e-6)


def test_annualization_matches_the_bar_size():
    assert bars_per_year("1h", "crypto") == 365 * 24
    assert bars_per_year("4h", "crypto") == 365 * 6
    assert bars_per_year("1h", "equity") == 252 * 7
    assert bars_per_year("1d", "equity") == 252


def test_book_price_is_not_slipped_twice():
    cfg = mae_config(market="crypto", whole_units=False, timeframe="1h")
    _qty, price, _dist = size_position(100_000, 100.0, 10.0, cfg, already_slipped=True)
    assert price == pytest.approx(100.0)
    _qty2, slipped, _dist2 = size_position(100_000, 100.0, 10.0, cfg, already_slipped=False)
    assert slipped == pytest.approx(100.0 * (1.0 + cfg.slippage))
