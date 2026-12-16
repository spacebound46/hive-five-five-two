/**
 * Wire types for the Hive ledger API.
 *
 * Source of truth: `docs/API.md` and the FastAPI service in `hive/api/app.py`.
 * Field names match the JSON. There is no order-entry request in this file.
 *
 * Base path: `/api/v1` (default origin `http://127.0.0.1:8000`, `hive serve --demo`).
 *
 *   GET /api/v1/health
 *   GET /api/v1/meta
 *   GET /api/v1/runs
 *   GET /api/v1/equity?run_id=
 *   GET /api/v1/trades?run_id=
 *   GET /api/v1/orders?run_id=
 *   GET /api/v1/positions?run_id=
 *   GET /api/v1/votes/latest?run_id=
 *   GET /api/v1/consensus/latest?run_id=
 *   GET /api/v1/risk?run_id=
 *   GET /api/v1/indicators/{symbol}?run_id=     symbol may contain a slash (BTC/USD)
 *   GET /api/v1/benchmark?run_id=
 *   GET /api/v1/snapshot?run_id=
 *   GET /api/v1/stream                         SSE, event name `snapshot`, data is a snapshot
 *   WS  /api/v1/ws                             server snapshot socket; the dashboard uses SSE instead
 *
 * Omit `run_id` to use the latest run. An unknown id is a 404.
 * Timestamps are ISO-8601. Non-finite floats arrive as null.
 * `participates` is 0 or 1. Weight-zero votes stay in the log and out of the agreement.
 */

export type LedgerMode = 'demo' | 'ledger';

export type RunKind = 'backtest' | 'walkforward' | 'paper_replay' | 'demo';

export type RunSplit = 'full' | 'train' | 'validation' | 'test' | 'walkforward_oos' | 'demo';

export type VoteDirection = 'long' | 'flat' | 'short';

export interface Health {
  ok: boolean;
  mode: LedgerMode;
  paper_only: boolean;
  live_orders_enabled: boolean;
}

export interface Meta extends Health {
  service: string;
  version: string;
}

export interface RunMetrics {
  total_return?: number | null;
  buy_hold_price_return?: number | null;
  buy_hold_net_return?: number | null;
  buy_hold_final_equity?: number | null;
  excess_vs_buy_hold_price?: number | null;
  excess_vs_buy_hold_net?: number | null;
  max_drawdown?: number | null;
  sharpe?: number | null;
  trades?: number | null;
  win_rate?: number | null;
  profit_factor?: number | null;
  exposure?: number | null;
  final_equity?: number | null;
  note?: string | null;
}

export interface Run {
  id: number;
  created_at: string;
  kind: RunKind | string;
  symbol: string | null;
  timeframe: string | null;
  venue: string | null;
  cost_mode: string | null;
  split: RunSplit | string | null;
  /** Present on the live store payload, alongside the parsed `params`. */
  params_json?: string | null;
  metrics_json?: string | null;
  params?: Record<string, unknown> | null;
  metrics?: RunMetrics | null;
  notes: string | null;
  data_sha256: string | null;
}

export interface EquityPoint {
  ts: string;
  equity: number;
  /** Buy-and-hold mark. Null when the store has no benchmark for that bar. */
  benchmark: number | null;
}

export interface Trade {
  id: number;
  run_id: number;
  symbol: string;
  entry_time: string;
  exit_time: string;
  entry_price: number;
  exit_price: number;
  qty: number;
  pnl: number;
  return_pct: number;
  reason: string;
  /** Negative when price traded below the entry. */
  mae_price: number | null;
  mfe_price: number | null;
  mae_r: number | null;
  mfe_r: number | null;
  bars_held: number | null;
}

export interface Order {
  id: number;
  run_id: number;
  ts: string;
  symbol: string;
  side: 'buy' | 'sell' | string;
  qty: number;
  price: number;
  fee: number;
  slippage: number;
  reason: string;
  /** Filled paper orders only. Rejected intents are risk events. */
  status: 'filled' | string;
}

export interface Position {
  id: number;
  run_id: number;
  symbol: string;
  qty: number;
  entry_price: number;
  entry_time: string;
  stop: number | null;
  target: number | null;
  status: 'open' | string;
}

export interface Vote {
  id: number;
  run_id: number;
  ts: string;
  symbol: string;
  voter: string;
  /** manus, claude, cursor, copilot, grok, kronos */
  owner: string;
  role: string;
  direction: VoteDirection | string;
  weight: number;
  strength: number;
  reason: string;
  /** 0 when weight is 0. Those rows are logged and left out of the agreement. */
  participates: number;
}

export interface Consensus {
  id: number;
  run_id: number;
  ts: string;
  symbol: string;
  direction: VoteDirection | string;
  /** Long weight×strength over participating weight. Not a plurality score. */
  agreement: number;
  threshold: number;
}

export interface RiskEvent {
  id: number;
  run_id: number;
  ts: string;
  symbol: string | null;
  kind: string;
  reason: string;
  approved: number;
}

export interface RiskState {
  killswitch: boolean;
  daily_loss_halt: boolean;
  /** Fraction of the UTC day's starting equity. 0.03 is a 3% halt. */
  halt_limit: number;
  paper_only: boolean;
  live_orders_enabled: boolean;
  latest_events: RiskEvent[];
  /** Set on GET /risk. Omitted from the snapshot copy. */
  run_id?: number | null;
}

export interface IndicatorReading {
  ts: string;
  symbol: string;
  name: string;
  value: number | null;
}

export interface Benchmark {
  buy_hold_price_return: number | null;
  buy_hold_net_return: number | null;
  buy_hold_final_equity: number | null;
  excess_vs_buy_hold_price: number | null;
  excess_vs_buy_hold_net: number | null;
  total_return: number | null;
  final_equity: number | null;
}

export interface SnapshotMeta {
  mode: LedgerMode;
  paper_only: boolean;
  live_orders_enabled: boolean;
}

/** GET /api/v1/snapshot, and the body of each SSE / WebSocket push. */
export interface Snapshot {
  meta: SnapshotMeta;
  run: Run | null;
  equity: EquityPoint[];
  trades: Trade[];
  open_positions: Position[];
  votes: Vote[];
  consensus: Consensus | null;
  risk: RiskState;
  indicators: IndicatorReading[];
}

export interface RunsResponse {
  runs: Run[];
}

export interface EquityResponse {
  run_id: number | null;
  equity: EquityPoint[];
}

export interface TradesResponse {
  run_id: number | null;
  trades: Trade[];
}

export interface OrdersResponse {
  run_id: number | null;
  orders: Order[];
}

export interface PositionsResponse {
  run_id: number | null;
  positions: Position[];
}

export interface VotesResponse {
  run_id: number | null;
  votes: Vote[];
}

export interface ConsensusResponse {
  run_id: number | null;
  consensus: Consensus | null;
}

export interface IndicatorsResponse {
  run_id: number | null;
  symbol: string;
  indicators: IndicatorReading[];
}

export interface BenchmarkResponse {
  run_id: number | null;
  benchmark: Benchmark;
}

/**
 * What the desk loads on open. Snapshot does not include the run registry,
 * filled orders, or the benchmark block, so those are separate reads.
 */
export interface CandleBar {
  ts: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
}

export interface SeriesPoint {
  ts: string;
  value: number;
}

export interface CandleMarker {
  ts: string;
  kind: 'entry' | 'exit' | string;
  price: number;
  side: string;
  trade_id: number | null;
  position_id: number | null;
}

/** GET /api/v1/candles/{symbol} */
export interface CandleChart {
  run_id: number | null;
  symbol: string;
  timeframe: string;
  source: 'demo' | 'cache' | string;
  venue: string | null;
  paper_only: boolean;
  candles: CandleBar[];
  overlays: {
    ema_50: SeriesPoint[];
    ema_200: SeriesPoint[];
    atr_stop: SeriesPoint[];
    vwap: SeriesPoint[];
    bb_upper: SeriesPoint[];
    bb_mid: SeriesPoint[];
    bb_lower: SeriesPoint[];
    kc_upper: SeriesPoint[];
    kc_mid: SeriesPoint[];
    kc_lower: SeriesPoint[];
    supertrend: SeriesPoint[];
    supertrend_dir: SeriesPoint[];
    rsi: SeriesPoint[];
    macd: SeriesPoint[];
    macd_signal: SeriesPoint[];
    macd_hist: SeriesPoint[];
    adx: SeriesPoint[];
  };
  markers: CandleMarker[];
}

export const CHART_SYMBOLS = ['BTC/USD', 'ETH/USD', 'SOL/USD'] as const;

export interface HiveDesk {
  snapshot: Snapshot;
  runs: Run[];
  orders: Order[];
  benchmark: BenchmarkResponse;
  candles: Partial<Record<(typeof CHART_SYMBOLS)[number], CandleChart>>;
}

export type FeedStatus = 'demo' | 'live' | 'connecting' | 'offline';

export const OWNERS = ['manus', 'claude', 'cursor', 'copilot', 'kronos', 'grok'] as const;

export type OwnerId = (typeof OWNERS)[number];
