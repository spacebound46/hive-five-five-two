"""Performance statistics. Sharpe uses the bar-size annualization factor."""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

from hive.config import StrategyConfig
from hive.data.ohlcv import bars_per_year


def summarize(
    equity: pd.Series,
    trades: list[dict],
    *,
    bars_in_market: int,
    decision_bars: int,
    cash: float,
    timeframe: str,
    market: str,
    benchmark: dict,
) -> dict:
    bpy = bars_per_year(timeframe, market)
    final_equity = float(equity.iloc[-1]) if len(equity) else cash
    total_return = final_equity / cash - 1.0 if cash else None
    rets = equity.pct_change().dropna()
    sharpe = _ratio(rets, bpy, downside=False)
    sortino = _ratio(rets, bpy, downside=True)
    drawdown = _max_drawdown(equity)
    years = _years(equity)
    cagr = None
    if years and final_equity > 0 and cash > 0:
        cagr = (final_equity / cash) ** (1.0 / years) - 1.0
    volatility = None
    if len(rets) >= 2 and float(rets.std(ddof=1)) > 0:
        volatility = float(rets.std(ddof=1) * math.sqrt(bpy))
    pnls = [float(trade["pnl"]) for trade in trades]
    wins = [pnl for pnl in pnls if pnl > 0]
    losses = [pnl for pnl in pnls if pnl <= 0]
    gross_loss = abs(sum(losses))
    profit_factor = (sum(wins) / gross_loss) if gross_loss else None
    exposure = (bars_in_market / decision_bars) if decision_bars else 0.0
    turnover = 0.0
    if cash:
        turnover = sum(abs(t["qty"]) * (abs(t["entry_price"]) + abs(t["exit_price"])) for t in trades) / cash
    mae = [t["mae_r"] for t in trades if t.get("mae_r") is not None and np.isfinite(t["mae_r"])]
    mfe = [t["mfe_r"] for t in trades if t.get("mfe_r") is not None and np.isfinite(t["mfe_r"])]
    calmar = None
    if cagr is not None and drawdown < 0:
        calmar = cagr / abs(drawdown)
    price_bh = benchmark.get("buy_hold_price_return")
    net_bh = benchmark.get("buy_hold_net_return")
    return {
        "final_equity": final_equity,
        "total_return": total_return,
        "cagr": cagr,
        "volatility": volatility,
        "sharpe": sharpe,
        "sortino": sortino,
        "max_drawdown": drawdown,
        "calmar": calmar,
        "trades": len(trades),
        "win_rate": (len(wins) / len(trades)) if trades else None,
        "profit_factor": profit_factor,
        "expectancy": (float(np.mean(pnls)) if pnls else None),
        "avg_win": (float(np.mean(wins)) if wins else None),
        "avg_loss": (float(np.mean(losses)) if losses else None),
        "largest_loss": (min(pnls) if pnls else None),
        "exposure": exposure,
        "turnover_notional_multiple": turnover,
        "avg_mae_r": (float(np.mean(mae)) if mae else None),
        "avg_mfe_r": (float(np.mean(mfe)) if mfe else None),
        "bars": int(decision_bars),
        "bars_per_year": bpy,
        "buy_hold_price_return": price_bh,
        "buy_hold_net_return": net_bh,
        "buy_hold_final_equity": benchmark.get("buy_hold_final_equity"),
        "excess_vs_buy_hold_price": (None if total_return is None or price_bh is None else total_return - price_bh),
        "excess_vs_buy_hold_net": (None if total_return is None or net_bh is None else total_return - net_bh),
        **{k: benchmark[k] for k in ("buy_hold_open_to_close_return", "buy_hold_qty") if k in benchmark},
    }


def buy_and_hold(frame: pd.DataFrame, cfg: StrategyConfig) -> tuple[dict, pd.Series]:
    """Buy the first open and hold. Price return uses the first and last close.

    That close-to-close figure is the one published with the QQQ CSV
    (+41.81% on the 3,478-bar file). ``buy_hold_net_return`` pays the same
    commission and one slippage adjustment on the entry and the exit.
    """
    cash = float(cfg.cash)
    first_open = float(frame.iloc[0]["open"])
    first_close = float(frame.iloc[0]["close"])
    last_close = float(frame.iloc[-1]["close"])
    px = first_open * (1.0 + cfg.slippage)
    unit = px * (1.0 + cfg.commission)
    qty = cash / unit if unit > 0 else 0.0
    if cfg.whole_units:
        qty = float(math.floor(qty + 1e-9))
    fee = qty * px * cfg.commission
    cash_left = cash - qty * px - fee
    marks = cash_left + qty * frame["close"].astype(float)
    exit_px = last_close * (1.0 - cfg.slippage)
    exit_fee = qty * exit_px * cfg.commission
    liquidated = cash_left + qty * exit_px - exit_fee
    stats = {
        "buy_hold_price_return": last_close / first_close - 1.0,
        "buy_hold_open_to_close_return": last_close / first_open - 1.0,
        "buy_hold_net_return": (liquidated / cash - 1.0) if cash else None,
        "buy_hold_final_equity": liquidated,
        "buy_hold_qty": qty,
    }
    return stats, marks


def _ratio(rets: pd.Series, bars_per_year_value: float, *, downside: bool) -> float | None:
    if len(rets) < 2:
        return None
    sample = rets[rets < 0] if downside else rets
    if len(sample) < 2:
        return None
    sigma = float(sample.std(ddof=1))
    if not math.isfinite(sigma) or sigma <= 0:
        return None
    return float(rets.mean() / sigma * math.sqrt(bars_per_year_value))


def _max_drawdown(equity: pd.Series) -> float:
    if equity.empty:
        return 0.0
    drawdown = equity.astype(float) / equity.astype(float).cummax() - 1.0
    return float(drawdown.min())


def _years(equity: pd.Series) -> float | None:
    if len(equity) < 2:
        return None
    seconds = (equity.index[-1] - equity.index[0]).total_seconds()
    if seconds <= 0:
        return None
    return seconds / 31_557_600.0
