"""Offline Phase 1 runs plus an optional public ccxt pull.

The headline numbers use the pre-registered Mae rules (2×ATR, 0.5% risk).
The stop grid is reported from the training window only; it is not used to
pick a full-sample winner.
"""

from __future__ import annotations

import json
from pathlib import Path

from hive.config import CRYPTO_SYMBOLS, CostModel, mae_config, manus_config
from hive.data.ohlcv import file_sha256, load_ohlcv, resample_ohlcv
from hive.engine.backtest import run_backtest
from hive.engine.walkforward import _evaluate, walk_forward
from hive.util import json_ready

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT / "sources/manus/hive-grok-quant-research-bundle/data"
HORIZON = ROOT / "sources/manus/qqq-strategy-review-horizon-bundle/qqq_2y_hourly.csv"
PRIMARY = BUNDLE / "qqq_2y_hourly.csv"
BASKET = ("QQQ", "XLK", "SMH", "IGV", "SOXX", "VGT", "FDN", "CIBR")

PUBLISHED_QQQ = {
    "trades": 185,
    "final_equity": 97975.81181702255,
    "total_return": -0.02024188182977449,
    "max_drawdown": -0.1525771511263604,
    "win_rate": 0.3945945945945946,
    "profit_factor": 1.0571387985117389,
    "buy_hold_price_return": 0.4180750268549298,
}


def run_phase1(*, network: bool = True) -> dict:
    primary = load_ohlcv(PRIMARY)
    summary = {
        "paper_only": True,
        "rules": {
            "profile": "mae",
            "trend": "EMA50 > EMA200 and close > EMA50",
            "momentum": "ROC(10) > 0, RSI(14) in [50, 70], close-to-close move > 0.8 ATR(14)",
            "volume": "volume >= 1.2 x 20-bar average",
            "atr_filter": "ATR/close between 0.2% and 5%",
            "stop": "2 x ATR on the signal timeframe, trailed from the high since entry, never loosened, checked on the entry bar",
            "time_stop": 40,
            "risk_fraction": 0.005,
            "daily_loss_halt": 0.03,
            "costs_base": {"commission": 0.0003, "slippage": 0.0002},
            "costs_stressed": {"commission": 0.0010, "slippage": 0.0005},
            "fill": "next bar open",
            "annualization_equity_1h": "sqrt(7*252)",
            "annualization_crypto_1h": "sqrt(24*365)",
            "annualization_crypto_4h": "sqrt(6*365)",
        },
        "primary_csv": _run_symbol(primary, "QQQ", PRIMARY, "equity", "1h"),
        "horizon_csv": _run_symbol(load_ohlcv(HORIZON), "QQQ", HORIZON, "equity", "1h"),
        "basket": [],
        "manus_qqq_parity": _manus_parity(primary),
        "walkforward_qqq_base": walk_forward(
            primary, _cfg("QQQ", "base", "equity", "1h"), rolling=True
        ),
    }
    stressed = _cfg("QQQ", "stressed", "equity", "1h")
    test_start = summary["walkforward_qqq_base"]["test_start"]
    summary["walkforward_qqq_stressed_test"] = _evaluate(
        primary, stressed, summary["walkforward_qqq_base"]["chosen_stop"], test_start
    )
    for symbol in BASKET:
        path = BUNDLE / f"{symbol}_hourly.csv"
        frame = load_ohlcv(path)
        summary["basket"].append(_run_symbol(frame, symbol, path, "equity", "1h"))
    summary["qqq_window_price_returns"] = _price_windows(primary)
    summary["crypto"] = _crypto(network)
    return json_ready(summary)


def _price_windows(frame, train: float = 0.50, validation: float = 0.25) -> dict:
    """Close-to-close return of each chronological slice.

    Walk-forward runs keep earlier bars for indicator warmup, so the
    buy-and-hold field inside a validation or test block is the benchmark
    of that whole frame, not of the slice alone. Use this block for the
    slice comparison.
    """
    n = len(frame)
    i_train = max(int(n * train), 5)
    i_val = min(max(int(n * (train + validation)), i_train + 2), n - 2)

    def block(sliver, label: str) -> dict:
        return {
            "label": label,
            "bars": int(len(sliver)),
            "start": sliver.index[0].isoformat(),
            "end": sliver.index[-1].isoformat(),
            "price_return": float(sliver["close"].iloc[-1] / sliver["close"].iloc[0] - 1.0),
        }

    return {
        "train": block(frame.iloc[:i_train], "train"),
        "validation": block(frame.iloc[i_train:i_val], "validation"),
        "test": block(frame.iloc[i_val:], "test"),
    }


def write_summary(summary: dict, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")


def _cfg(symbol: str, cost_name: str, market: str, timeframe: str):
    cost = CostModel.named(cost_name)
    return mae_config(
        cash=100_000.0,
        commission=cost.commission,
        slippage=cost.slippage,
        cost_name=cost.name,
        symbol=symbol,
        timeframe=timeframe,
        market=market,
        venue="csv",
        record_votes=False,
    )


def _run_symbol(frame, symbol: str, path: Path, market: str, timeframe: str) -> dict:
    quality = dict(frame.attrs.get("quality") or {})
    out = {
        "symbol": symbol,
        "path": str(path.relative_to(ROOT)),
        "sha256": file_sha256(path),
        "rows": int(len(frame)),
        "quality": quality,
        "costs": {},
    }
    for name in ("base", "stressed"):
        result = run_backtest(frame, _cfg(symbol, name, market, timeframe))
        out["costs"][name] = _slim(result.metrics)
    return out


def _slim(metrics: dict) -> dict:
    keys = (
        "final_equity",
        "total_return",
        "cagr",
        "volatility",
        "sharpe",
        "sortino",
        "max_drawdown",
        "calmar",
        "trades",
        "win_rate",
        "profit_factor",
        "expectancy",
        "avg_win",
        "avg_loss",
        "largest_loss",
        "exposure",
        "turnover_notional_multiple",
        "avg_mae_r",
        "avg_mfe_r",
        "bars",
        "bars_per_year",
        "buy_hold_price_return",
        "buy_hold_net_return",
        "buy_hold_final_equity",
        "excess_vs_buy_hold_price",
        "excess_vs_buy_hold_net",
    )
    return {key: metrics.get(key) for key in keys}


def _manus_parity(frame) -> dict:
    result = run_backtest(frame, manus_config(symbol="QQQ", timeframe="1h", market="equity"))
    got = result.metrics
    diffs = {}
    for key, published in PUBLISHED_QQQ.items():
        value = got.get(key)
        diffs[key] = {
            "published": published,
            "engine": value,
            "abs_diff": None if value is None else abs(float(value) - float(published)),
        }
    return {"published_source": "sources/manus/hive-grok-quant-research-bundle/results/csv_base_results.json", "diffs": diffs}


def _crypto(network: bool) -> dict:
    payload = {
        "attempted": network,
        "venue": None,
        "note": "Public ccxt candles only. No API key is read. 4h bars are aggregated from 1h and labeled at completion.",
        "symbols": [],
        "errors": [],
    }
    if not network:
        payload["errors"].append("network disabled")
        return payload
    from hive.data.ccxt_feed import cache_path, fetch_ohlcv, public_exchange, save_cache

    client = None
    venue = None
    for candidate in ("coinbaseexchange", "kraken"):
        try:
            client = public_exchange(candidate)
            venue = candidate
            break
        except Exception as exc:
            payload["errors"].append(f"{candidate}: {exc}")
    if client is None:
        return payload
    payload["venue"] = venue
    cache_root = ROOT / "data" / "cache"
    for symbol in CRYPTO_SYMBOLS:
        try:
            hourly = fetch_ohlcv(venue, symbol, "1h", exchange=client)
            path = save_cache(hourly, cache_path(cache_root, venue, symbol, "1h"))
            four = resample_ohlcv(hourly, "4h")
            four_path = save_cache(four, cache_path(cache_root, venue, symbol, "4h"))
            entry = {
                "symbol": symbol,
                "hourly_rows": int(len(hourly)),
                "hourly_start": hourly.index[0].isoformat(),
                "hourly_end": hourly.index[-1].isoformat(),
                "hourly_cache": str(path),
                "four_hour_rows": int(len(four)),
                "four_hour_cache": str(four_path),
                "costs": {"1h": {}, "4h": {}},
            }
            for timeframe, data in (("1h", hourly), ("4h", four)):
                for name in ("base", "stressed"):
                    cfg = _cfg(symbol, name, "crypto", timeframe)
                    cfg.venue = venue
                    result = run_backtest(data, cfg)
                    entry["costs"][timeframe][name] = _slim(result.metrics)
            payload["symbols"].append(entry)
        except Exception as exc:
            payload["errors"].append(f"{symbol}: {type(exc).__name__}: {exc}")
    return payload


def main() -> int:
    summary = run_phase1(network=True)
    destination = ROOT / "results" / "phase1" / "summary.json"
    write_summary(summary, destination)
    print(destination)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
