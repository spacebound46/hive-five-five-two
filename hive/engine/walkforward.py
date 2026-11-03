"""Chronological splits and rolling walk-forward.

Stop multiples are chosen from training Sharpe only. Validation and test
frames keep the earlier bars so EMA200 and ATR are warm, and entries are
masked to the split. That is the rewarm fix: a split is not recomputed
from an empty history.
"""

from __future__ import annotations

import math
from dataclasses import replace

import pandas as pd

from hive.config import StrategyConfig
from hive.engine.backtest import run_backtest


def select_stop(
    train_scores: dict[float, dict],
    default: float = 2.0,
    min_trades: int = 3,
) -> tuple[float, str]:
    """Pick a stop multiple. The argument is the training grid and nothing else."""
    best_stop = default
    best_sharpe = -math.inf
    found = False
    for stop in sorted(train_scores):
        metrics = train_scores[stop]
        trades = int(metrics.get("trades") or 0)
        sharpe = metrics.get("sharpe")
        if trades < min_trades or sharpe is None or not math.isfinite(float(sharpe)):
            continue
        if float(sharpe) > best_sharpe:
            best_sharpe = float(sharpe)
            best_stop = float(stop)
            found = True
    if found:
        return best_stop, "selected on train Sharpe with at least the minimum trade count"
    return default, "default 2x ATR; no training candidate had enough trades"


def walk_forward(
    frame: pd.DataFrame,
    cfg: StrategyConfig,
    stops: tuple[float, ...] = (1.5, 2.0, 2.5, 3.0),
    train: float = 0.50,
    validation: float = 0.25,
    min_trades: int = 3,
    rolling: bool = True,
) -> dict:
    if train <= 0 or validation <= 0 or train + validation >= 1:
        raise ValueError("train and validation fractions must leave a test tail")
    n = len(frame)
    if n < 30:
        raise ValueError("walk-forward needs at least 30 bars")
    i_train = max(int(n * train), 5)
    i_val = max(int(n * (train + validation)), i_train + 2)
    i_val = min(i_val, n - 2)
    train_grid = _grid(frame.iloc[:i_train], cfg, stops, entry_start=None)
    chosen, note = select_stop(train_grid, default=cfg.stop_atr, min_trades=min_trades)
    validation_metrics = _evaluate(frame.iloc[:i_val], cfg, chosen, frame.index[i_train])
    test_metrics = _evaluate(frame, cfg, chosen, frame.index[i_val])
    folds = []
    if rolling:
        folds = _rolling(frame, cfg, stops, min_trades)
    return {
        "symbol": cfg.symbol,
        "timeframe": cfg.timeframe,
        "market": cfg.market,
        "cost_name": cfg.cost_name,
        "stops": list(stops),
        "train_end": frame.index[i_train - 1].isoformat(),
        "validation_end": frame.index[i_val - 1].isoformat(),
        "test_start": frame.index[i_val].isoformat(),
        "train_grid": {str(stop): metrics for stop, metrics in train_grid.items()},
        "chosen_stop": chosen,
        "selection_note": note,
        "selection_inputs": "train_grid_only",
        "validation": validation_metrics,
        "test": test_metrics,
        "rolling_folds": folds,
    }


def _grid(frame: pd.DataFrame, cfg: StrategyConfig, stops, entry_start) -> dict[float, dict]:
    scores = {}
    for stop in stops:
        scores[float(stop)] = _evaluate(frame, cfg, float(stop), entry_start)
    return scores


def _evaluate(frame: pd.DataFrame, cfg: StrategyConfig, stop: float, entry_start) -> dict:
    run_cfg = replace(
        cfg,
        stop_atr=stop,
        entry_start=entry_start,
        entry_end=None,
        close_at_end=True,
        liquidate_equity=True,
        record_votes=False,
    )
    result = run_backtest(frame, run_cfg)
    keep = (
        "total_return",
        "sharpe",
        "max_drawdown",
        "trades",
        "win_rate",
        "profit_factor",
        "exposure",
        "final_equity",
        "buy_hold_price_return",
        "buy_hold_net_return",
        "excess_vs_buy_hold_price",
        "avg_mae_r",
        "avg_mfe_r",
    )
    return {key: result.metrics.get(key) for key in keep}


def _rolling(frame: pd.DataFrame, cfg: StrategyConfig, stops, min_trades: int) -> list[dict]:
    n = len(frame)
    train_min = max(int(n * 0.40), cfg.ema_slow + 5, 20)
    fold = max(int(n * 0.10), 15)
    folds = []
    start = train_min
    while start + 5 < n:
        end = min(n, start + fold)
        grid = _grid(frame.iloc[:start], cfg, stops, entry_start=None)
        chosen, note = select_stop(grid, default=cfg.stop_atr, min_trades=min_trades)
        tested = _evaluate(frame.iloc[:end], cfg, chosen, frame.index[start])
        folds.append(
            {
                "train_end": frame.index[start - 1].isoformat(),
                "test_end": frame.index[end - 1].isoformat(),
                "chosen_stop": chosen,
                "selection_note": note,
                "test": tested,
            }
        )
        if end == n:
            break
        start = end
    return folds
