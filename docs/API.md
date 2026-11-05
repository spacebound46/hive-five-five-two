# Hive ledger API

Read-only JSON for a separate dashboard. The process does not accept orders. `POST`, `PUT`, and `DELETE` are not implemented and return 405.

```bash
hive serve --demo
```

Default bind is `127.0.0.1:8000`. `--demo` (also the default when `--ledger` is omitted) loads an in-memory sample so the dashboard has rows without a feed.

The real paper book is:

```bash
hive serve --ledger data/ledger.sqlite
```

That file is created the first time if it is missing. The API stays read-only. Candles come from the cache written by `hive data pull`, under `data/cache/<venue>/` (default venue `coinbaseexchange`, so `data/cache/coinbaseexchange/BTC_USD_1h.csv`). A symbol that has not been downloaded returns 404. Pass `--cache` and `--venue` if the files live somewhere else. Nothing in this process reads an exchange API key.

Coinbase Exchange public candles are `1m`, `5m`, `15m`, `1h`, `6h`, and `1d`. It rejects `4h` (`Unsupported granularity`). The default download is `1h,6h,1d`. A `4h` chart in this API is a file already in the cache, or demo data. Research code can still resample 1h bars into 4h locally. If one requested size is rejected, the other sizes are still saved.

CORS allows GET from any origin because the payload is a local research ledger. Do not expose the port past localhost.

Every list endpoint takes an optional `run_id`. Omit it to use the latest run. An unknown id returns 404.

## Endpoints

| Method | Path | Body |
|---|---|---|
| GET | `/api/v1/health` | Liveness and the paper-only flag |
| GET | `/api/v1/meta` | Same, plus service name and version |
| GET | `/api/v1/runs` | Run registry |
| GET | `/api/v1/equity` | Equity and buy-and-hold marks |
| GET | `/api/v1/trades` | Closed trades, including MAE/MFE |
| GET | `/api/v1/orders` | Filled paper orders |
| GET | `/api/v1/positions` | Open positions |
| GET | `/api/v1/votes/latest` | Latest bar of votes, one row per voter |
| GET | `/api/v1/consensus/latest` | Latest agreement |
| GET | `/api/v1/risk` | Killswitch, halt, recent risk events |
| GET | `/api/v1/indicators/{symbol}` | Latest indicator values. The symbol may contain a slash (`BTC/USD`) |
| GET | `/api/v1/candles/{symbol}` | Cached or seeded OHLCV, overlay series, and ledger entry/exit markers |
| GET | `/api/v1/benchmark` | Strategy and buy-and-hold returns for the run |
| GET | `/api/v1/snapshot` | One payload of the pieces above |
| GET | `/api/v1/stream` | Server-sent events. Each event is `event: snapshot` and a JSON `data` line with the snapshot |
| WS | `/api/v1/ws` | The same snapshot, pushed on connect and again every 15 seconds |

## Shapes

`GET /api/v1/health`

```json
{"ok": true, "mode": "demo", "paper_only": true, "live_orders_enabled": false}
```

`mode` is `demo` or `ledger`.

`GET /api/v1/runs`

```json
{
  "runs": [
    {
      "id": 1,
      "created_at": "2026-11-03T22:00:00+00:00",
      "kind": "demo",
      "symbol": "BTC/USD",
      "timeframe": "1h",
      "venue": "demo",
      "cost_mode": "base",
      "split": "demo",
      "params": {"profile": "mae", "paper_only": true, "min_agreement": 0.6},
      "metrics": {"total_return": 0.012, "buy_hold_price_return": 0.034, "trades": 1},
      "notes": "Demo ledger for the dashboard. Numbers are illustrative.",
      "data_sha256": null
    }
  ]
}
```

`kind` is `backtest`, `walkforward`, `paper_replay`, or `demo`. `split` is `full`, `train`, `validation`, `test`, `walkforward_oos`, or `demo`.

`GET /api/v1/equity`

```json
{
  "run_id": 1,
  "equity": [
    {"ts": "2026-10-01T00:00:00+00:00", "equity": 100000.0, "benchmark": 100000.0}
  ]
}
```

`GET /api/v1/trades`

```json
{
  "run_id": 1,
  "trades": [
    {
      "id": 1,
      "run_id": 1,
      "symbol": "BTC/USD",
      "entry_time": "2026-10-01T00:00:00+00:00",
      "exit_time": "2026-10-02T00:00:00+00:00",
      "entry_price": 60000.0,
      "exit_price": 60600.0,
      "qty": 0.05,
      "pnl": 28.5,
      "return_pct": 0.0095,
      "reason": "time",
      "mae_price": -120.0,
      "mfe_price": 700.0,
      "mae_r": -0.5,
      "mfe_r": 2.9,
      "bars_held": 24
    }
  ]
}
```

`mae_price` is negative when price traded below the entry. `mae_r` divides that by the initial stop distance.

`GET /api/v1/orders`

```json
{
  "run_id": 1,
  "orders": [
    {
      "id": 1, "run_id": 1, "ts": "2026-10-03T00:00:00+00:00",
      "symbol": "BTC/USD", "side": "buy", "qty": 0.04, "price": 61050.0,
      "fee": 0.73, "slippage": 0.0002, "reason": "entry", "status": "filled"
    }
  ]
}
```

`status` is `filled`. Rejected intents are risk events, not orders. Nothing here is sent to an exchange.

`GET /api/v1/positions`

```json
{
  "run_id": 1,
  "positions": [
    {
      "id": 1, "run_id": 1, "symbol": "BTC/USD", "qty": 0.04,
      "entry_price": 61050.0, "entry_time": "2026-10-03T00:00:00+00:00",
      "stop": 59800.0, "target": null, "status": "open"
    }
  ]
}
```

`GET /api/v1/votes/latest`

```json
{
  "run_id": 1,
  "votes": [
    {
      "id": 1, "run_id": 1, "ts": "2026-10-04T00:00:00+00:00",
      "symbol": "BTC/USD", "voter": "trend", "owner": "manus", "role": "orchestrator",
      "direction": "long", "weight": 1.0, "strength": 1.0,
      "reason": "EMA50 above EMA200 and close above EMA50", "participates": 1
    }
  ]
}
```

`owner` is `manus`, `claude`, `cursor`, `copilot`, `grok`, or `kronos`. `participates` is 0 when `weight` is 0. Those votes are logged and left out of the agreement math.

`GET /api/v1/consensus/latest`

```json
{
  "run_id": 1,
  "consensus": {
    "id": 1, "run_id": 1, "ts": "2026-10-04T00:00:00+00:00",
    "symbol": "BTC/USD", "direction": "long", "agreement": 0.6666667, "threshold": 0.6
  }
}
```

`direction` is `long` or `flat`. The engine does not open shorts.

`GET /api/v1/risk`

```json
{
  "killswitch": false,
  "daily_loss_halt": false,
  "halt_limit": 0.03,
  "paper_only": true,
  "live_orders_enabled": false,
  "latest_events": [],
  "run_id": 1
}
```

The killswitch is changed with `hive kill` / `hive unkill`, not with this API.

`GET /api/v1/indicators/BTC/USD`

```json
{
  "run_id": 1,
  "symbol": "BTC/USD",
  "indicators": [
    {"ts": "2026-10-04T00:00:00+00:00", "symbol": "BTC/USD", "name": "rsi", "value": 58.0}
  ]
}
```

`GET /api/v1/candles/BTC/USD?timeframe=1h&limit=300`

`timeframe` is `1h`, `4h`, or `1d` for files this API already knows how to read. `limit` is the trailing bar count (1–5000, default 300). Optional `run_id` selects the ledger used for markers. Optional `venue` selects the cache folder when not in demo mode (default `coinbaseexchange`). Do not download `4h` from Coinbase Exchange; that venue has no 4-hour candle.

Demo mode (`hive serve --demo`) synthesizes BTC, ETH, and SOL. It does not call a venue. Ledger mode reads `data/cache/<venue>/<SYMBOL>_<timeframe>.csv` from `hive data pull` and returns 404 when that file is missing. The route never places an order and never fetches on a request.

```json
{
  "run_id": 1,
  "symbol": "BTC/USD",
  "timeframe": "1h",
  "source": "demo",
  "venue": "demo",
  "paper_only": true,
  "candles": [
    {"ts": "2026-10-04T00:00:00+00:00", "open": 60000.0, "high": 60500.0, "low": 59800.0, "close": 60200.0, "volume": 12.0}
  ],
  "overlays": {
    "ema_50": [{"ts": "2026-10-04T00:00:00+00:00", "value": 60100.0}],
    "ema_200": [],
    "atr_stop": [],
    "vwap": [],
    "bb_upper": [],
    "bb_mid": [],
    "bb_lower": [],
    "kc_upper": [],
    "kc_mid": [],
    "kc_lower": [],
    "supertrend": [],
    "supertrend_dir": [],
    "rsi": [],
    "macd": [],
    "macd_signal": [],
    "macd_hist": [],
    "adx": []
  },
  "markers": [
    {"ts": "2026-10-01T00:00:00+00:00", "kind": "entry", "price": 60000.0, "side": "buy", "trade_id": 1, "position_id": null},
    {"ts": "2026-10-02T00:00:00+00:00", "kind": "exit", "price": 60600.0, "side": "sell", "trade_id": 1, "position_id": null}
  ]
}
```

`source` is `demo` or `cache`. Overlay points with a non-finite value are omitted, so EMA200 starts only after its warmup. `atr_stop` is the long chandelier: 22-bar high minus 2×ATR(14), the same multiple as the engine's default stop. Markers are closed-trade entries and exits plus open-position entries for this symbol whose time falls inside the returned window. `supertrend_dir` is `1` up and `-1` down.

`GET /api/v1/benchmark`

```json
{
  "run_id": 1,
  "benchmark": {
    "buy_hold_price_return": 0.034,
    "buy_hold_net_return": null,
    "buy_hold_final_equity": null,
    "excess_vs_buy_hold_price": null,
    "excess_vs_buy_hold_net": null,
    "total_return": 0.012,
    "final_equity": null
  }
}
```

Real backtest runs fill the nulls. `buy_hold_price_return` is last close over first close, minus one. `buy_hold_net_return` buys the first open and sells the last close with the same commission and one slippage adjustment.

`GET /api/v1/snapshot` returns:

```json
{
  "meta": {"mode": "demo", "paper_only": true, "live_orders_enabled": false},
  "run": {},
  "equity": [],
  "trades": [],
  "open_positions": [],
  "votes": [],
  "consensus": {},
  "risk": {},
  "indicators": []
}
```

The SSE stream and the websocket send that same object. Non-finite floats are JSON `null`.
