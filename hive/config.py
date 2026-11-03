"""Frozen defaults.

Mae's baseline is long-only: EMA50 above EMA200, ROC(10) > 0, RSI between
50 and 70, a close-to-close move greater than 0.8×ATR, volume at least
1.2× its 20-bar average, and ATR/close inside 0.2%–5%. Stops are 2×ATR on
the signal timeframe and never loosen. Risk is 0.5% of equity unless the
caller sets another value inside 0.5%–1%.
"""

from __future__ import annotations

from dataclasses import dataclass

CORE_VOTERS = ("trend", "momentum", "breakout_volume")

ZERO_WEIGHT_VOTERS = (
    "macd",
    "adx_regime",
    "squeeze",
    "supertrend",
    "stoch_rsi",
    "obv",
    "vwap",
    "kronos",
    "grok_sentiment",
)

VOTER_OWNERS = {
    "trend": "manus",
    "momentum": "claude",
    "breakout_volume": "copilot",
    "kronos": "kronos",
    "grok_sentiment": "grok",
    "macd": "cursor",
    "adx_regime": "cursor",
    "squeeze": "cursor",
    "supertrend": "cursor",
    "stoch_rsi": "cursor",
    "obv": "cursor",
    "vwap": "cursor",
}

AI_ROLES = {
    "manus": "orchestrator",
    "claude": "reviewer",
    "cursor": "engine",
    "copilot": "feeds",
    "grok": "narrator",
    "kronos": "forecaster",
}

US_VENUES = ("coinbaseexchange", "coinbase", "kraken")
CRYPTO_SYMBOLS = ("BTC/USD", "ETH/USD", "SOL/USD")

BASE_COMMISSION = 0.0003
BASE_SLIPPAGE = 0.0002
STRESSED_COMMISSION = 0.0010
STRESSED_SLIPPAGE = 0.0005


@dataclass(frozen=True)
class CostModel:
    commission: float
    slippage: float
    name: str

    @staticmethod
    def named(name: str) -> "CostModel":
        key = name.lower()
        if key == "base":
            return CostModel(BASE_COMMISSION, BASE_SLIPPAGE, "base")
        if key == "stressed":
            return CostModel(STRESSED_COMMISSION, STRESSED_SLIPPAGE, "stressed")
        raise ValueError("cost model must be 'base' or 'stressed'")


def validate_risk_fraction(risk: float) -> float:
    if not (0.005 - 1e-12) <= float(risk) <= (0.01 + 1e-12):
        raise ValueError("risk fraction must be between 0.5% and 1% of equity")
    return float(risk)


@dataclass
class StrategyConfig:
    """Runtime settings for one backtest, walk-forward fold, or paper step.

    ``profile='mae'`` is the baseline. ``profile='manus_sma'`` replays the
    published QQQ 20/80 engine, including its decision not to test the stop
    on the entry bar, so published totals can be checked.
    """

    profile: str = "mae"
    cash: float = 100_000.0
    commission: float = BASE_COMMISSION
    slippage: float = BASE_SLIPPAGE
    cost_name: str = "base"
    risk_fraction: float = 0.005
    stop_atr: float = 2.0
    target_atr: float | None = None
    max_hold: int | None = 40
    trail: bool = True
    check_stop_on_entry: bool = True
    whole_units: bool = False
    max_alloc: float = 1.0
    min_agreement: float = 0.60
    daily_loss_halt: float | None = 0.03
    killswitch: bool = False
    atr_min: float = 0.002
    atr_max: float = 0.05
    impulse_atr: float = 0.8
    volume_mult: float = 1.2
    volume_window: int = 20
    roc_period: int = 10
    rsi_period: int = 14
    atr_period: int = 14
    ema_fast: int = 50
    ema_slow: int = 200
    donchian: int = 20
    sma_fast: int = 20
    sma_slow: int = 80
    atr_sma_period: int = 20
    close_at_end: bool = True
    liquidate_equity: bool = True
    allow_reentry_same_bar: bool = False
    market: str = "equity"
    timeframe: str = "1h"
    symbol: str = ""
    venue: str = "csv"
    record_votes: bool = False
    entry_start: object | None = None
    entry_end: object | None = None
    kronos_model: object | None = None
    grok_model: object | None = None
    extra_weights: dict | None = None

    def __post_init__(self) -> None:
        if self.profile == "mae":
            validate_risk_fraction(self.risk_fraction)
        if self.commission < 0 or self.slippage < 0:
            raise ValueError("commission and slippage must be non-negative")
        if not 0 < self.min_agreement <= 1:
            raise ValueError("min_agreement must be in (0, 1]")
        if self.market not in {"equity", "crypto"}:
            raise ValueError("market must be equity or crypto")

    def to_public_dict(self) -> dict:
        return {
            "profile": self.profile,
            "cash": self.cash,
            "commission": self.commission,
            "slippage": self.slippage,
            "cost_name": self.cost_name,
            "risk_fraction": self.risk_fraction,
            "stop_atr": self.stop_atr,
            "target_atr": self.target_atr,
            "max_hold": self.max_hold,
            "trail": self.trail,
            "check_stop_on_entry": self.check_stop_on_entry,
            "whole_units": self.whole_units,
            "max_alloc": self.max_alloc,
            "min_agreement": self.min_agreement,
            "daily_loss_halt": self.daily_loss_halt,
            "atr_min": self.atr_min,
            "atr_max": self.atr_max,
            "impulse_atr": self.impulse_atr,
            "volume_mult": self.volume_mult,
            "roc_period": self.roc_period,
            "rsi_period": self.rsi_period,
            "atr_period": self.atr_period,
            "ema_fast": self.ema_fast,
            "ema_slow": self.ema_slow,
            "donchian": self.donchian,
            "market": self.market,
            "timeframe": self.timeframe,
            "symbol": self.symbol,
            "venue": self.venue,
            "close_at_end": self.close_at_end,
            "entry_start": _iso(self.entry_start),
            "entry_end": _iso(self.entry_end),
            "extra_weights": dict(self.extra_weights or {}),
        }


def _iso(value: object) -> str | None:
    if value is None:
        return None
    return str(value)


def mae_config(**overrides) -> StrategyConfig:
    market = overrides.get("market", "equity")
    overrides.setdefault("whole_units", market == "equity")
    overrides.setdefault("market", market)
    return StrategyConfig(**overrides)


def manus_config(**overrides) -> StrategyConfig:
    base = dict(
        profile="manus_sma",
        commission=BASE_COMMISSION,
        slippage=BASE_SLIPPAGE,
        cost_name="base",
        risk_fraction=0.01,
        stop_atr=2.5,
        target_atr=None,
        max_hold=None,
        trail=False,
        check_stop_on_entry=False,
        whole_units=True,
        max_alloc=1.0,
        daily_loss_halt=None,
        close_at_end=True,
        liquidate_equity=False,
        allow_reentry_same_bar=True,
        sma_fast=20,
        sma_slow=80,
        atr_sma_period=20,
        market="equity",
        timeframe="1h",
        record_votes=False,
    )
    base.update(overrides)
    return StrategyConfig(**base)
