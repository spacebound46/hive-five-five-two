"""One execution loop for backtests and recorded paper replays.

A signal on a completed bar fills at the next bar's open. The stop is
checked on that entry bar. A trailing stop is ratcheted only after the
bar closes, and it is never moved down.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from hive.config import AI_ROLES, VOTER_OWNERS, StrategyConfig
from hive.costs import commission_fee, slipped_price
from hive.engine.metrics import buy_and_hold, summarize
from hive.engine.sizing import size_position
from hive.signals.prepare import prepare

_CORE_WEIGHT = {
    "trend": 1.0,
    "momentum": 1.0,
    "breakout_volume": 1.0,
}
_VOTE_REASONS = {
    "trend": "EMA50 above EMA200 and close above EMA50",
    "momentum": "ROC positive, RSI between 50 and 70, move greater than 0.8 ATR",
    "breakout_volume": "close above the prior 20-bar high and volume at least 1.2x",
    "macd": "MACD histogram positive; weight 0 until validated",
    "adx_regime": "ADX >= 25 and +DI > -DI; weight 0 until validated",
    "squeeze": "Bollinger squeeze released; weight 0 until validated",
    "supertrend": "supertrend up; weight 0 until validated",
    "stoch_rsi": "stochastic RSI rising and below 80; weight 0 until validated",
    "obv": "on-balance volume rising; weight 0 until validated",
    "vwap": "close above session VWAP; weight 0 until validated",
    "kronos": "kronos stub; walk-forward only; weight 0 until validated",
    "grok_sentiment": "grok sentiment stub; logged only; weight 0 until validated",
}


@dataclass
class Position:
    qty: float
    entry_price: float
    entry_time: pd.Timestamp
    entry_index: int
    stop: float
    target: float | None
    stop_dist: float
    peak_high: float
    entry_fee: float
    mae: float = 0.0
    mfe: float = 0.0


@dataclass
class RunState:
    cash: float
    position: Position | None = None
    day: str | None = None
    day_start: float = 0.0
    halted: bool = False
    trades: list = field(default_factory=list)
    orders: list = field(default_factory=list)
    votes: list = field(default_factory=list)
    latest_votes: list = field(default_factory=list)
    risk_events: list = field(default_factory=list)
    equity_ts: list = field(default_factory=list)
    equity_values: list = field(default_factory=list)
    bars_in_market: int = 0
    decision_bars: int = 0
    order_seq: int = 0


@dataclass
class BacktestResult:
    equity: pd.Series
    benchmark: pd.Series
    trades: list
    orders: list
    votes: list
    latest_votes: list
    risk_events: list
    open_position: dict | None
    metrics: dict
    config: dict


def run_backtest(frame: pd.DataFrame, cfg: StrategyConfig) -> BacktestResult:
    prepared = prepare(frame, cfg)
    return run_prepared(prepared, cfg)


def run_prepared(frame: pd.DataFrame, cfg: StrategyConfig) -> BacktestResult:
    required = {"open", "high", "low", "close", "entry_ok", "exit_ok", "atr"}
    missing = required - set(frame.columns)
    if missing:
        raise ValueError(f"prepared frame is missing {sorted(missing)}")
    if len(frame) < 3:
        raise ValueError("need at least 3 bars")
    work = frame.copy()
    work["entry_ok"] = work["entry_ok"].fillna(False).astype(bool)
    work["exit_ok"] = work["exit_ok"].fillna(False).astype(bool)
    state = RunState(cash=float(cfg.cash))
    kronos = cfg.kronos_model
    grok = cfg.grok_model
    if cfg.profile != "manus_sma":
        state.equity_ts.append(work.index[0])
        state.equity_values.append(state.cash)
    for i in range(1, len(work)):
        bar = work.iloc[i]
        signal = work.iloc[i - 1]
        ts = work.index[i]
        state.decision_bars += 1
        _roll_day(state, ts, bar)
        exited = False
        held_this_bar = state.position is not None
        if state.position is not None:
            _excursion(state.position, bar)
            if bool(signal["exit_ok"]):
                reason = str(signal["exit_reason"]) if "exit_reason" in work.columns and signal["exit_reason"] else "signal"
                _close(state, ts, i, float(bar["open"]), reason or "signal", cfg)
                exited = True
            elif cfg.max_hold is not None and (i - state.position.entry_index) >= cfg.max_hold:
                _close(state, ts, i, float(bar["open"]), "time", cfg)
                exited = True
        if state.position is not None:
            if float(bar["open"]) <= state.position.stop:
                _close(state, ts, i, float(bar["open"]), "gap_stop", cfg)
                exited = True
            elif float(bar["low"]) <= state.position.stop:
                _close(state, ts, i, state.position.stop, "stop", cfg)
                exited = True
            elif _target_hit(state.position, bar, gap=True):
                _close(state, ts, i, float(bar["open"]), "gap_target", cfg)
                exited = True
            elif _target_hit(state.position, bar, gap=False):
                _close(state, ts, i, state.position.target, "target", cfg)
                exited = True
        can_enter = state.position is None and (cfg.allow_reentry_same_bar or not exited)
        if can_enter and bool(signal["entry_ok"]):
            veto = _veto(state, cfg)
            if veto:
                _risk(state, signal.name if hasattr(signal, "name") else work.index[i - 1], cfg.symbol, veto)
            else:
                atr = float(signal["atr"])
                if np.isfinite(atr) and atr > 0:
                    qty, px, stop_dist = size_position(state.cash, float(bar["open"]), atr, cfg)
                    if qty > 0:
                        _open(state, ts, i, qty, px, stop_dist, float(bar["high"]), cfg)
                        held_this_bar = True
                        if cfg.check_stop_on_entry and state.position is not None:
                            _excursion(state.position, bar)
                            if float(bar["open"]) <= state.position.stop:
                                _close(state, ts, i, float(bar["open"]), "gap_stop", cfg)
                            elif float(bar["low"]) <= state.position.stop:
                                _close(state, ts, i, state.position.stop, "stop", cfg)
                            elif _target_hit(state.position, bar, gap=True):
                                _close(state, ts, i, float(bar["open"]), "gap_target", cfg)
                            elif _target_hit(state.position, bar, gap=False):
                                _close(state, ts, i, state.position.target, "target", cfg)
                    else:
                        _risk(state, work.index[i - 1], cfg.symbol, "size_zero")
        if state.position is not None and cfg.trail:
            _ratchet(state.position, bar, cfg)
        mark = state.cash + (state.position.qty * float(bar["close"]) if state.position else 0.0)
        _update_halt(state, ts, mark, cfg)
        state.equity_ts.append(ts)
        state.equity_values.append(mark)
        if held_this_bar or state.position is not None:
            state.bars_in_market += 1
        _log_votes(state, work, i - 1, cfg, kronos, grok)
    if cfg.close_at_end and state.position is not None:
        last_i = len(work) - 1
        last = work.iloc[last_i]
        _close(state, work.index[last_i], last_i, float(last["close"]), "end", cfg)
        if cfg.liquidate_equity and state.equity_values:
            state.equity_values[-1] = state.cash
    equity = pd.Series(state.equity_values, index=pd.DatetimeIndex(state.equity_ts), dtype=float)
    equity = equity[~equity.index.duplicated(keep="last")]
    bh_stats, bh_curve = buy_and_hold(work, cfg)
    benchmark = bh_curve.reindex(equity.index).astype(float)
    if cfg.liquidate_equity and len(benchmark):
        benchmark.iloc[-1] = bh_stats["buy_hold_final_equity"]
    metrics = summarize(
        equity,
        state.trades,
        bars_in_market=state.bars_in_market,
        decision_bars=state.decision_bars,
        cash=cfg.cash,
        timeframe=cfg.timeframe,
        market=cfg.market,
        benchmark=bh_stats,
    )
    metrics["symbol"] = cfg.symbol
    metrics["cost_name"] = cfg.cost_name
    metrics["profile"] = cfg.profile
    open_position = None
    if state.position is not None:
        pos = state.position
        open_position = {
            "symbol": cfg.symbol,
            "qty": pos.qty,
            "entry_price": pos.entry_price,
            "entry_time": pos.entry_time.isoformat(),
            "stop": pos.stop,
            "target": pos.target,
            "status": "open",
        }
    return BacktestResult(
        equity=equity,
        benchmark=benchmark,
        trades=state.trades,
        orders=state.orders,
        votes=state.votes,
        latest_votes=state.latest_votes,
        risk_events=state.risk_events,
        open_position=open_position,
        metrics=metrics,
        config=cfg.to_public_dict(),
    )


def _roll_day(state: RunState, ts, bar) -> None:
    stamp = pd.Timestamp(ts)
    if stamp.tzinfo is None:
        stamp = stamp.tz_localize("UTC")
    else:
        stamp = stamp.tz_convert("UTC")
    key = stamp.strftime("%Y-%m-%d")
    if state.day == key:
        return
    marked = state.cash
    if state.position is not None:
        marked += state.position.qty * float(bar["open"])
    state.day = key
    state.day_start = marked
    state.halted = False


def _veto(state: RunState, cfg: StrategyConfig) -> str | None:
    if cfg.killswitch:
        return "killswitch"
    if state.halted:
        return "daily_loss_halt"
    return None


def _update_halt(state: RunState, ts, mark: float, cfg: StrategyConfig) -> None:
    if cfg.daily_loss_halt is None or state.day_start <= 0:
        return
    if mark <= state.day_start * (1.0 - cfg.daily_loss_halt):
        if not state.halted:
            _risk(state, ts, cfg.symbol, "daily_loss_halt")
        state.halted = True


def _risk(state: RunState, ts, symbol: str, kind: str) -> None:
    state.risk_events.append(
        {
            "ts": pd.Timestamp(ts).isoformat(),
            "symbol": symbol,
            "kind": kind,
            "reason": kind,
            "approved": 0,
        }
    )


def _excursion(position: Position, bar) -> None:
    position.mae = min(position.mae, float(bar["low"]) - position.entry_price)
    position.mfe = max(position.mfe, float(bar["high"]) - position.entry_price)


def _ratchet(position: Position, bar, cfg: StrategyConfig) -> None:
    atr = float(bar["atr"]) if "atr" in bar.index else np.nan
    if not np.isfinite(atr) or atr <= 0:
        return
    position.peak_high = max(position.peak_high, float(bar["high"]))
    candidate = position.peak_high - cfg.stop_atr * atr
    if np.isfinite(candidate):
        position.stop = max(position.stop, float(candidate))


def _target_hit(position: Position | None, bar, *, gap: bool) -> bool:
    if position is None or position.target is None:
        return False
    if gap:
        return float(bar["open"]) >= position.target
    return float(bar["high"]) >= position.target


def _open(state: RunState, ts, index: int, qty: float, px: float, stop_dist: float, high: float, cfg: StrategyConfig) -> None:
    fee = commission_fee(qty * px, cfg.commission)
    state.cash -= qty * px + fee
    target = px + cfg.target_atr * (stop_dist / cfg.stop_atr) if cfg.target_atr else None
    state.position = Position(
        qty=qty,
        entry_price=px,
        entry_time=pd.Timestamp(ts),
        entry_index=index,
        stop=px - stop_dist,
        target=target,
        stop_dist=stop_dist,
        peak_high=high,
        entry_fee=fee,
    )
    state.order_seq += 1
    state.orders.append(
        {
            "id": state.order_seq,
            "ts": pd.Timestamp(ts).isoformat(),
            "symbol": cfg.symbol,
            "side": "buy",
            "qty": qty,
            "price": px,
            "fee": fee,
            "slippage": cfg.slippage,
            "reason": "entry",
            "status": "filled",
        }
    )


def _close(state: RunState, ts, index: int, raw_price: float, reason: str, cfg: StrategyConfig) -> None:
    position = state.position
    if position is None:
        return
    exit_px = slipped_price(raw_price, "sell", cfg.slippage)
    fee = commission_fee(position.qty * exit_px, cfg.commission)
    state.cash += position.qty * exit_px - fee
    if cfg.profile == "manus_sma":
        pnl = position.qty * (exit_px - position.entry_price) - fee
    else:
        pnl = position.qty * (exit_px - position.entry_price) - fee - position.entry_fee
    notional = position.qty * position.entry_price
    state.trades.append(
        {
            "symbol": cfg.symbol,
            "entry_time": position.entry_time.isoformat(),
            "exit_time": pd.Timestamp(ts).isoformat(),
            "entry_price": position.entry_price,
            "exit_price": exit_px,
            "qty": position.qty,
            "pnl": pnl,
            "return_pct": (pnl / notional) if notional else None,
            "reason": reason,
            "mae_price": position.mae,
            "mfe_price": position.mfe,
            "mae_r": (position.mae / position.stop_dist) if position.stop_dist else None,
            "mfe_r": (position.mfe / position.stop_dist) if position.stop_dist else None,
            "bars_held": int(index - position.entry_index),
            "entry_fee": position.entry_fee,
            "exit_fee": fee,
            "initial_stop_distance": position.stop_dist,
        }
    )
    state.order_seq += 1
    state.orders.append(
        {
            "id": state.order_seq,
            "ts": pd.Timestamp(ts).isoformat(),
            "symbol": cfg.symbol,
            "side": "sell",
            "qty": position.qty,
            "price": exit_px,
            "fee": fee,
            "slippage": cfg.slippage,
            "reason": reason,
            "status": "filled",
        }
    )
    state.position = None


def _log_votes(state: RunState, frame: pd.DataFrame, signal_index: int, cfg: StrategyConfig, kronos, grok) -> None:
    row = frame.iloc[signal_index]
    ts = pd.Timestamp(frame.index[signal_index]).isoformat()
    batch = []
    for column, voter in (
        ("vote_trend", "trend"),
        ("vote_momentum", "momentum"),
        ("vote_breakout_volume", "breakout_volume"),
        ("vote_macd", "macd"),
        ("vote_adx_regime", "adx_regime"),
        ("vote_squeeze", "squeeze"),
        ("vote_supertrend", "supertrend"),
        ("vote_stoch_rsi", "stoch_rsi"),
        ("vote_obv", "obv"),
        ("vote_vwap", "vwap"),
    ):
        if column not in frame.columns:
            continue
        flag = bool(row[column]) if pd.notna(row[column]) else False
        weight = _CORE_WEIGHT.get(voter, 0.0)
        if cfg.extra_weights and voter in cfg.extra_weights:
            weight = float(cfg.extra_weights[voter])
        batch.append(_vote_row(ts, cfg.symbol, voter, "long" if flag else "flat", weight, 1.0 if flag else 0.0, _VOTE_REASONS[voter]))
    batch.append(_model_vote(ts, cfg, "kronos", kronos, frame, signal_index))
    batch.append(_model_vote(ts, cfg, "grok_sentiment", grok, frame, signal_index))
    state.latest_votes = batch
    if cfg.record_votes:
        state.votes.extend(batch)


def _model_vote(ts: str, cfg: StrategyConfig, voter: str, model, frame: pd.DataFrame, signal_index: int) -> dict:
    note = _VOTE_REASONS[voter]
    direction = "flat"
    strength = 0.0
    if model is not None:
        history = frame.iloc[: signal_index + 1]
        payload = model.predict_bar(history) if voter == "kronos" else model.assess(history)
        direction = str(payload.get("direction", "flat"))
        strength = float(payload.get("strength", 0.0) or 0.0)
        note = str(payload.get("note", note))
        if "asof" in payload and payload["asof"] != pd.Timestamp(history.index[-1]).isoformat():
            raise RuntimeError(f"{voter} reported an as-of timestamp outside its history")
    return _vote_row(ts, cfg.symbol, voter, direction, 0.0, strength, note)


def _vote_row(ts, symbol, voter, direction, weight, strength, reason) -> dict:
    owner = VOTER_OWNERS[voter]
    return {
        "ts": ts,
        "symbol": symbol,
        "voter": voter,
        "owner": owner,
        "role": AI_ROLES[owner],
        "direction": direction,
        "weight": weight,
        "strength": strength,
        "reason": reason,
        "participates": weight > 0,
    }
