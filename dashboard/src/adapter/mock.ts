import type { Benchmark, CandleBar, CandleMarker, HiveDesk, Order, RiskEvent, Run, Snapshot, Trade, Vote } from '../types/hive';
import { agreementOf } from './agreement';
import { candleChart } from './overlays';
import { curveStats } from './metrics';
import { mulberry32 } from './prng';

const START_MS = Date.parse('2026-10-20T00:00:00Z');
const BARS = 200;
const STEP_MS = 3_600_000;
const STARTING = 100_000;
const COMMISSION = 0.0003;
const SLIPPAGE = 0.0002;
const SYMBOL = 'BTC/USD';
const THRESHOLD = 0.6;

function iso(ms: number): string {
  return new Date(ms).toISOString().replace('.000Z', '+00:00');
}

function round(value: number, digits: number): number {
  const scale = 10 ** digits;
  return Math.round(value * scale) / scale;
}

interface Bar extends CandleBar {}

function synth(seed: number, startPrice: number, vol: number): Bar[] {
  const rand = mulberry32(seed);
  const wick = mulberry32(seed + 17);
  const out: Bar[] = [];
  let price = startPrice;
  for (let i = 0; i < BARS; i += 1) {
    const t = i / (BARS - 1);
    const drift = t < 0.35 ? 0.0009 : t < 0.55 ? -0.0016 : 0.0007;
    const shock = (rand() - 0.5) * vol;
    const close = round(Math.max(0.5, price * (1 + drift + shock)), seed === 552 ? 2 : 2);
    const open = i === 0 ? close : out[i - 1].close;
    const up = Math.abs(wick() - 0.25) * close * 0.004;
    const down = Math.abs(wick() - 0.35) * close * 0.004;
    out.push({
      ts: iso(START_MS + i * STEP_MS),
      open,
      high: round(Math.max(open, close) + up, 2),
      low: round(Math.max(0.05, Math.min(open, close) - down), 2),
      close,
      volume: Math.round(50 + wick() * 400),
    });
    price = close;
  }
  return out;
}

function prices(): Bar[] {
  return synth(552, 61240, 0.012);
}

interface Fill {
  index: number;
  side: 'buy' | 'sell';
  qty: number;
  reason: string;
}

const FILLS: readonly Fill[] = [
  { index: 12, side: 'buy', qty: 0.7, reason: 'entry' },
  { index: 118, side: 'sell', qty: 0.7, reason: 'signal' },
  { index: 150, side: 'buy', qty: 0.32, reason: 'entry' },
];

function buildBook(bars: readonly Bar[]) {
  let cash = STARTING;
  let qty = 0;
  let entryPrice = 0;
  let entryIndex = 0;
  let mae = 0;
  let mfe = 0;
  const orders: Order[] = [];
  const trades: Trade[] = [];
  const equity: Snapshot['equity'] = [];
  const bench0 = bars[0].close;
  let orderId = 1;
  let tradeId = 1;
  let peak = STARTING;

  const at = new Map<number, Fill[]>();
  for (const fill of FILLS) {
    const list = at.get(fill.index) ?? [];
    list.push(fill);
    at.set(fill.index, list);
  }

  for (let i = 0; i < bars.length; i += 1) {
    const close = bars[i].close;
    for (const fill of at.get(i) ?? []) {
      const slipped = fill.side === 'buy' ? close * (1 + SLIPPAGE) : close * (1 - SLIPPAGE);
      const fee = slipped * fill.qty * COMMISSION;
      if (fill.side === 'buy') {
        cash -= slipped * fill.qty + fee;
        entryPrice = slipped;
        entryIndex = i;
        qty = fill.qty;
        mae = 0;
        mfe = 0;
      } else if (qty > 0) {
        cash += slipped * fill.qty - fee;
        const pnl = (slipped - entryPrice) * qty - fee - entryPrice * qty * COMMISSION;
        trades.push({
          id: tradeId,
          run_id: 3,
          symbol: SYMBOL,
          entry_time: bars[entryIndex].ts,
          exit_time: bars[i].ts,
          entry_price: round(entryPrice, 2),
          exit_price: round(slipped, 2),
          qty,
          pnl: round(pnl, 2),
          return_pct: round(pnl / (entryPrice * qty), 4),
          reason: fill.reason,
          mae_price: round(mae, 2),
          mfe_price: round(mfe, 2),
          mae_r: entryPrice > 0 ? round(mae / (entryPrice * 0.02), 2) : null,
          mfe_r: entryPrice > 0 ? round(mfe / (entryPrice * 0.02), 2) : null,
          bars_held: i - entryIndex,
        });
        tradeId += 1;
        qty = 0;
      }
      orders.push({
        id: orderId,
        run_id: 3,
        ts: bars[i].ts,
        symbol: SYMBOL,
        side: fill.side,
        qty: fill.qty,
        price: round(slipped, 2),
        fee: round(fee, 2),
        slippage: SLIPPAGE,
        reason: fill.reason,
        status: 'filled',
      });
      orderId += 1;
    }
    if (qty > 0) {
      const excursion = close - entryPrice;
      mae = Math.min(mae, excursion);
      mfe = Math.max(mfe, excursion);
    }
    const marked = cash + qty * close;
    peak = Math.max(peak, marked);
    equity.push({
      ts: bars[i].ts,
      equity: round(marked, 2),
      benchmark: round(STARTING * (close / bench0), 2),
    });
  }

  const last = bars[bars.length - 1];
  const position = qty
    ? [
        {
          id: 1,
          run_id: 3,
          symbol: SYMBOL,
          qty,
          entry_price: round(entryPrice, 2),
          entry_time: bars[entryIndex].ts,
          stop: round(entryPrice - last.close * 0.02, 2),
          target: null,
          status: 'open' as const,
        },
      ]
    : [];

  return { orders, trades, equity, position, lastClose: last.close, openQty: qty, peak };
}

const VOTE_ROWS: Array<Omit<Vote, 'id' | 'run_id' | 'ts' | 'symbol'>> = [
  { voter: 'trend', owner: 'manus', role: 'orchestrator', direction: 'long', weight: 1, strength: 1, reason: 'EMA50 above EMA200 and close above EMA50', participates: 1 },
  { voter: 'momentum', owner: 'claude', role: 'reviewer', direction: 'long', weight: 1, strength: 1, reason: 'ROC positive and RSI between 50 and 70', participates: 1 },
  { voter: 'breakout_volume', owner: 'copilot', role: 'feeds', direction: 'flat', weight: 1, strength: 0, reason: 'volume or breakout did not confirm', participates: 1 },
  { voter: 'macd', owner: 'cursor', role: 'engine', direction: 'long', weight: 0, strength: 1, reason: 'weight 0 until validated', participates: 0 },
  { voter: 'adx_regime', owner: 'cursor', role: 'engine', direction: 'long', weight: 0, strength: 1, reason: 'weight 0 until validated', participates: 0 },
  { voter: 'squeeze', owner: 'cursor', role: 'engine', direction: 'flat', weight: 0, strength: 0, reason: 'weight 0 until validated', participates: 0 },
  { voter: 'supertrend', owner: 'cursor', role: 'engine', direction: 'long', weight: 0, strength: 1, reason: 'weight 0 until validated', participates: 0 },
  { voter: 'stoch_rsi', owner: 'cursor', role: 'engine', direction: 'flat', weight: 0, strength: 0, reason: 'weight 0 until validated', participates: 0 },
  { voter: 'obv', owner: 'cursor', role: 'engine', direction: 'long', weight: 0, strength: 1, reason: 'weight 0 until validated', participates: 0 },
  { voter: 'vwap', owner: 'cursor', role: 'engine', direction: 'long', weight: 0, strength: 1, reason: 'weight 0 until validated', participates: 0 },
  { voter: 'kronos', owner: 'kronos', role: 'forecaster', direction: 'flat', weight: 0, strength: 0, reason: 'stub; weight 0; consensus=neutral; strength=0.00; confidence=0.00; not a live connection', participates: 0 },
  { voter: 'grok_sentiment', owner: 'grok', role: 'narrator', direction: 'flat', weight: 0, strength: 0, reason: 'stub; weight 0; logged only; not a live connection', participates: 0 },
];

function asRun(partial: Omit<Run, 'params_json' | 'metrics_json'> & { params: Record<string, unknown>; metrics: Run['metrics'] }): Run {
  return {
    ...partial,
    params_json: JSON.stringify(partial.params),
    metrics_json: JSON.stringify(partial.metrics ?? {}),
  };
}

function benchmarkFrom(stats: ReturnType<typeof curveStats>, netDrag: number): Benchmark {
  const price = stats.benchmarkReturn;
  const net = price == null ? null : price - netDrag;
  const finalEquity = stats.endingEquity;
  const holdFinal = stats.benchmarkReturn == null ? null : stats.startingEquity * (1 + stats.benchmarkReturn);
  return {
    buy_hold_price_return: price,
    buy_hold_net_return: net,
    buy_hold_final_equity: holdFinal,
    excess_vs_buy_hold_price: stats.excess,
    excess_vs_buy_hold_net: net == null ? null : stats.paperReturn - net,
    total_return: stats.paperReturn,
    final_equity: finalEquity,
  };
}

/** Seeded desk in the ledger JSON shape. Two calls return the same tree. */
export function buildDemoDesk(): HiveDesk {
  const bars = prices();
  const book = buildBook(bars);
  const asOf = bars[bars.length - 1].ts;
  const stats = curveStats(book.equity, 1);
  const score = agreementOf(VOTE_ROWS, THRESHOLD);
  const votes: Vote[] = VOTE_ROWS.map((row, index) => ({
    id: index + 1,
    run_id: 3,
    ts: asOf,
    symbol: SYMBOL,
    ...row,
  }));
  const exposure = book.openQty > 0 ? (book.openQty * book.lastClose) / stats.endingEquity : 0;
  const metrics = {
    total_return: round(stats.paperReturn, 6),
    buy_hold_price_return: stats.benchmarkReturn == null ? null : round(stats.benchmarkReturn, 6),
    max_drawdown: round(stats.maxDrawdown, 6),
    sharpe: stats.sharpe == null ? null : round(stats.sharpe, 4),
    trades: book.trades.length,
    win_rate: book.trades.length ? book.trades.filter((trade) => trade.pnl > 0).length / book.trades.length : null,
    profit_factor: null,
    exposure: round(exposure, 4),
    final_equity: stats.endingEquity,
    note: 'Seeded sample in the ledger shape. Not a live or backtest result.',
  };
  const benchmark = benchmarkFrom(stats, COMMISSION * 2 + SLIPPAGE);
  const events: RiskEvent[] = [
    {
      id: 1,
      run_id: 3,
      ts: asOf,
      symbol: SYMBOL,
      kind: 'info',
      reason: 'Demo ledger. Killswitch off. Daily-loss halt not tripped.',
      approved: 1,
    },
  ];

  const run = asRun({
    id: 3,
    created_at: bars[0].ts,
    kind: 'demo',
    symbol: SYMBOL,
    timeframe: '1h',
    venue: 'demo',
    cost_mode: 'base',
    split: 'demo',
    params: { profile: 'mae', paper_only: true, min_agreement: THRESHOLD, risk_fraction: 0.005, stop_atr: 2 },
    metrics,
    notes: 'Demo ledger for the dashboard. Numbers are illustrative.',
    data_sha256: null,
  });

  const runs: Run[] = [
    asRun({
      id: 1,
      created_at: '2026-06-01T00:00:00+00:00',
      kind: 'backtest',
      symbol: SYMBOL,
      timeframe: '1h',
      venue: 'coinbaseexchange',
      cost_mode: 'base',
      split: 'full',
      params: { profile: 'mae', min_agreement: 0.6 },
      metrics: {
        total_return: 0.41,
        buy_hold_price_return: 0.22,
        max_drawdown: -0.08,
        sharpe: 1.4,
        trades: 18,
        note: 'Full sample. Not evidence.',
      },
      notes: 'In-sample backtest. Do not promote it.',
      data_sha256: null,
    }),
    asRun({
      id: 2,
      created_at: '2026-09-12T00:00:00+00:00',
      kind: 'walkforward',
      symbol: SYMBOL,
      timeframe: '1h',
      venue: 'coinbaseexchange',
      cost_mode: 'stressed',
      split: 'walkforward_oos',
      params: { profile: 'mae', min_agreement: 0.6 },
      metrics: {
        total_return: 0.04,
        buy_hold_price_return: 0.11,
        max_drawdown: -0.09,
        sharpe: 0.35,
        trades: 7,
        note: 'Out of sample. Hold still leads.',
      },
      notes: 'Walk-forward out of sample. The hold won after stressed costs.',
      data_sha256: null,
    }),
    run,
  ];

  const indicators = {
    ema_50: round(book.lastClose * 0.988, 2),
    ema_200: round(book.lastClose * 0.941, 2),
    rsi: 58.4,
    roc: 0.011,
    atr: round(book.lastClose * 0.012, 2),
    atr_pct: 0.012,
    adx: 22.5,
    macd_hist: round(book.lastClose * 0.00035, 2),
    volume_ratio: 1.08,
  };

  const snapshot: Snapshot = {
    meta: { mode: 'demo', paper_only: true, live_orders_enabled: false },
    run,
    equity: book.equity,
    trades: book.trades,
    open_positions: book.position,
    votes,
    consensus: {
      id: 1,
      run_id: 3,
      ts: asOf,
      symbol: SYMBOL,
      direction: score.direction,
      agreement: score.agreement,
      threshold: score.threshold,
    },
    risk: {
      killswitch: false,
      daily_loss_halt: false,
      halt_limit: 0.03,
      paper_only: true,
      live_orders_enabled: false,
      latest_events: events,
    },
    indicators: Object.entries(indicators).map(([name, value]) => ({
      ts: asOf,
      symbol: SYMBOL,
      name,
      value,
    })),
  };

  const btcMarkers: CandleMarker[] = [
    ...book.trades.flatMap((trade) => [
      { ts: trade.entry_time, kind: 'entry' as const, price: trade.entry_price, side: 'buy', trade_id: trade.id, position_id: null },
      { ts: trade.exit_time, kind: 'exit' as const, price: trade.exit_price, side: 'sell', trade_id: trade.id, position_id: null },
    ]),
    ...book.position.map((position) => ({
      ts: position.entry_time,
      kind: 'entry' as const,
      price: position.entry_price,
      side: 'buy',
      trade_id: null,
      position_id: position.id,
    })),
  ];
  const candles = {
    'BTC/USD': { ...candleChart(SYMBOL, bars, btcMarkers), run_id: 3 },
    'ETH/USD': candleChart('ETH/USD', synth(22, 3240, 0.016), []),
    'SOL/USD': candleChart('SOL/USD', synth(33, 148.5, 0.022), []),
  };

  return {
    snapshot,
    runs,
    orders: book.orders,
    benchmark: { run_id: 3, benchmark },
    candles,
  };
}

export function createDemoAdapter() {
  const desk = buildDemoDesk();
  return {
    mode: 'demo' as const,
    async getDesk(): Promise<HiveDesk> {
      return buildDemoDesk();
    },
    subscribe(onSnapshot: (snapshot: Snapshot) => void): () => void {
      const timer = setInterval(() => onSnapshot(buildDemoDesk().snapshot), 15000);
      return () => clearInterval(timer);
    },
    desk,
  };
}
