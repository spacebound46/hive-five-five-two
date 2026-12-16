import type { CandleBar, HiveDesk, Run } from '../types/hive';
import { curveStats } from './metrics';

/** Sentence required on every dashboard view. */
export const RESEARCH_FOOTER =
  'Research-only; not investment advice; historical backtests do not establish future performance.';

export const SKILL_VERSION = 'hive-dashboard-spec@1';

export const ETF_BASKET = ['QQQ', 'XLK', 'SMH', 'IGV', 'SOXX', 'VGT', 'FDN', 'CIBR'] as const;

export const CRYPTO_SET = [
  { label: 'BTC-USD', symbol: 'BTC/USD' },
  { label: 'ETH-USD', symbol: 'ETH/USD' },
  { label: 'SOL-USD', symbol: 'SOL/USD' },
] as const;

const SPARSE_TRADES = 30;
const VOL_TARGET = 0.2;

export interface UniverseRow {
  label: string;
  symbol: string;
  family: 'etf' | 'crypto';
  regime: string | null;
  signal: string | null;
  volatility: number | null;
  scaledExposure: number | null;
  dataQuality: 'ok' | 'demo' | 'missing';
  sincePrior: string;
  artifact: boolean;
}

export interface ChangeRow {
  field: 'portfolio' | 'signal' | 'regime' | 'exposure' | 'data-quality';
  status: 'changed' | 'unchanged' | 'missing-input';
  detail: string;
}

export interface AgentCard {
  role: string;
  status: string;
  handoff: string;
  output: string;
  runId: number | null;
  skillVersion: string;
}

export interface AuditEvent {
  id: string;
  ts: string;
  kind: string;
  detail: string;
  runId: number | null;
}

export interface CorrelationPair {
  left: string;
  right: string;
  value: number | null;
  observations: number;
}

export interface PortfolioFacts {
  equity: number | null;
  cash: number | null;
  cashNote: string;
  fees: number;
  costMode: string | null;
  slippage: number | null;
  commission: number | null;
  heat: number | null;
  heatNote: string;
  gross: number | null;
  net: number | null;
  volScaledGross: number | null;
  volScaledNet: number | null;
  exposureNote: string;
  drawdown: number | null;
  trades: number;
  sparse: boolean;
  dailyHalt: boolean;
  haltLimit: number;
}

export interface ResearchView {
  illustrative: boolean;
  portfolio: PortfolioFacts;
  universe: UniverseRow[];
  correlation: {
    pairs: CorrelationPair[];
    observations: number;
    asOf: string | null;
    note: string;
  };
  changes: ChangeRow[];
  priorRunId: number | null;
  agents: AgentCard[];
  audit: AuditEvent[];
  methodology: { label: string; value: string }[];
}

export function buildResearch(desk: HiveDesk, illustrative = false): ResearchView {
  const portfolio = portfolioFacts(desk);
  const prior = priorRun(desk);
  return {
    illustrative,
    portfolio,
    universe: universeRows(desk, prior),
    correlation: correlationView(desk, illustrative),
    changes: changeRows(desk, prior),
    priorRunId: prior?.id ?? null,
    agents: agentRoom(desk),
    audit: auditTrail(desk),
    methodology: methodology(desk, portfolio),
  };
}

export function portfolioFacts(desk: HiveDesk): PortfolioFacts {
  const { snapshot, orders } = desk;
  const equity = snapshot.equity.length ? snapshot.equity[snapshot.equity.length - 1].equity : null;
  const stats = curveStats(snapshot.equity, 1);
  const marks = new Map<string, number>();
  for (const chart of Object.values(desk.candles)) {
    if (!chart || chart.candles.length === 0) continue;
    marks.set(chart.symbol, chart.candles[chart.candles.length - 1].close);
  }
  let grossNotional = 0;
  let heatDollars = 0;
  let heatKnown = snapshot.open_positions.length === 0;
  let marked = snapshot.open_positions.length === 0;
  for (const position of snapshot.open_positions) {
    const mark = marks.get(position.symbol);
    if (mark != null && Number.isFinite(mark)) {
      grossNotional += Math.abs(position.qty * mark);
      marked = true;
    } else {
      marked = false;
    }
    if (position.stop != null && Number.isFinite(position.stop)) {
      heatDollars += Math.abs(position.qty * (position.entry_price - position.stop));
      heatKnown = true;
    } else {
      heatKnown = false;
    }
  }
  const gross = equity != null && equity > 0 && marked ? grossNotional / equity : null;
  const net = gross;
  const runSymbol = snapshot.run?.symbol ?? null;
  const vol = runSymbol ? realizedVol(desk.candles[runSymbol as 'BTC/USD']?.candles) : null;
  const volScale = vol != null && vol > 0 ? vol / VOL_TARGET : null;
  const fees = orders.reduce((sum, order) => sum + (Number.isFinite(order.fee) ? order.fee : 0), 0);
  const params = snapshot.run?.params ?? {};
  const slippage = numberParam(params, 'slippage');
  const commission = numberParam(params, 'commission');
  const trades = snapshot.trades.length;
  return {
    equity,
    cash: equity != null && marked ? equity - grossNotional : null,
    cashNote: marked
      ? 'Cash is equity minus open paper marks. The ledger does not store a separate cash line on the snapshot.'
      : 'Cash is a missing input: an open position has no candle mark.',
    fees,
    costMode: snapshot.run?.cost_mode ?? null,
    slippage,
    commission,
    heat: equity != null && equity > 0 && heatKnown ? heatDollars / equity : null,
    heatNote: heatKnown
      ? 'Heat is open quantity times the entry-to-stop distance, divided by equity.'
      : 'Heat is a missing input: a position has no stop.',
    gross,
    net,
    volScaledGross: gross != null && volScale != null ? gross * volScale : null,
    volScaledNet: net != null && volScale != null ? net * volScale : null,
    exposureNote:
      volScale == null
        ? 'Volatility-scaled exposure needs a realized-vol estimate from the run symbol candles. That input is missing, so the blank is not a zero exposure.'
        : `Volatility-scaled exposure is gross or net times realized vol / ${VOL_TARGET}. Long-only, so net equals gross.`,
    drawdown: snapshot.equity.length ? stats.maxDrawdown : null,
    trades,
    sparse: trades < SPARSE_TRADES,
    dailyHalt: snapshot.risk.daily_loss_halt,
    haltLimit: snapshot.risk.halt_limit,
  };
}

function universeRows(desk: HiveDesk, prior: Run | null): UniverseRow[] {
  const etf: UniverseRow[] = ETF_BASKET.map((label) => ({
    label,
    symbol: label,
    family: 'etf',
    regime: null,
    signal: null,
    volatility: null,
    scaledExposure: null,
    dataQuality: 'missing',
    sincePrior: 'Missing input. This ledger has no ETF bars, so there is no change to report.',
    artifact: true,
  }));
  const crypto: UniverseRow[] = CRYPTO_SET.map((item) => cryptoRow(desk, item.label, item.symbol, prior));
  return [...etf, ...crypto];
}

function cryptoRow(desk: HiveDesk, label: string, symbol: string, prior: Run | null): UniverseRow {
  const chart = desk.candles[symbol as 'BTC/USD'];
  const candles = chart?.candles ?? [];
  const quality: UniverseRow['dataQuality'] = candles.length === 0 ? 'missing' : chart?.source === 'demo' ? 'demo' : 'ok';
  const adx = lastOverlay(chart?.overlays.adx);
  const regime = adx == null ? null : adx >= 25 ? 'trend' : 'range';
  const active = desk.snapshot.run?.symbol === symbol || desk.snapshot.consensus?.symbol === symbol;
  const signal = active ? desk.snapshot.consensus?.direction ?? null : candles.length ? 'no vote on this symbol' : null;
  const volatility = realizedVol(candles);
  const position = desk.snapshot.open_positions.find((row) => row.symbol === symbol);
  const equity = desk.snapshot.equity.at(-1)?.equity ?? null;
  const mark = candles.at(-1)?.close ?? null;
  let scaled: number | null = null;
  if (quality === 'missing' || equity == null || equity <= 0 || volatility == null) {
    scaled = null;
  } else if (!position || mark == null) {
    scaled = 0;
  } else {
    scaled = (Math.abs(position.qty * mark) / equity) * (volatility / VOL_TARGET);
  }
  const priorSymbol = prior?.symbol ?? null;
  let sincePrior = 'No prior run in the registry.';
  let artifact = false;
  if (quality === 'missing') {
    sincePrior = 'Missing input. No candles for this symbol, so a blank is not a flat signal.';
    artifact = true;
  } else if (prior && priorSymbol && priorSymbol !== symbol) {
    sincePrior = `Prior run ${prior.id} is ${priorSymbol}. A difference here is not a change in ${label}.`;
    artifact = true;
  } else if (prior) {
    sincePrior = `Prior run ${prior.id} (${prior.split ?? 'unsplit'}) does not store a per-symbol regime.`;
    artifact = true;
  }
  return {
    label,
    symbol,
    family: 'crypto',
    regime,
    signal,
    volatility,
    scaledExposure: scaled,
    dataQuality: quality,
    sincePrior,
    artifact,
  };
}

function correlationView(desk: HiveDesk, illustrative: boolean): ResearchView['correlation'] {
  const series = CRYPTO_SET.map((item) => ({
    label: item.label,
    candles: desk.candles[item.symbol as 'BTC/USD']?.candles ?? [],
  }));
  const pairs: CorrelationPair[] = [];
  let observations = 0;
  let asOf: string | null = null;
  for (let i = 0; i < series.length; i += 1) {
    for (let j = i + 1; j < series.length; j += 1) {
      const aligned = alignReturns(series[i].candles, series[j].candles);
      observations = Math.max(observations, aligned.returnsA.length);
      asOf = aligned.asOf ?? asOf;
      pairs.push({
        left: series[i].label,
        right: series[j].label,
        value: pearson(aligned.returnsA, aligned.returnsB),
        observations: aligned.returnsA.length,
      });
    }
  }
  const note = illustrative
    ? 'Demo candles are illustrative. The window is the overlapping closes in this payload, not a research result.'
    : 'Pearson correlation of close-to-close returns on the overlapping candle window.';
  return { pairs, observations, asOf, note };
}

function changeRows(desk: HiveDesk, prior: Run | null): ChangeRow[] {
  const current = desk.snapshot.run;
  if (!prior || !current) {
    return [
      field('portfolio', 'missing-input', 'No earlier run is in the registry, so a portfolio change cannot be told from a missing input.'),
      field('signal', 'missing-input', 'No prior vote tape is loaded with this snapshot.'),
      field('regime', 'missing-input', 'No prior regime is stored on the run registry.'),
      field('exposure', 'missing-input', 'No prior exposure is available.'),
      field('data-quality', 'missing-input', 'No prior venue or data-quality flag is available.'),
    ];
  }
  const portfolio = compareNumber(
    'portfolio',
    current.metrics?.total_return,
    prior.metrics?.total_return,
    `Run ${current.id} total return versus run ${prior.id}.`,
  );
  const exposure = compareNumber(
    'exposure',
    current.metrics?.exposure,
    prior.metrics?.exposure,
    `Run ${current.id} exposure versus run ${prior.id}.`,
  );
  const signal: ChangeRow = {
    field: 'signal',
    status: 'missing-input',
    detail: `Run ${prior.id} has no vote tape in this payload. The current consensus is ${desk.snapshot.consensus?.direction ?? 'missing'}, and that gap is not a signal change.`,
  };
  const regime: ChangeRow = {
    field: 'regime',
    status: 'missing-input',
    detail: 'Regime is computed from the candles on screen. The registry does not store the prior regime, so this is a missing input.',
  };
  const leftVenue = [current.venue, current.timeframe].filter(Boolean).join(' ');
  const rightVenue = [prior.venue, prior.timeframe].filter(Boolean).join(' ');
  const dataQuality: ChangeRow = !leftVenue || !rightVenue
    ? field('data-quality', 'missing-input', 'Venue or timeframe is missing on one of the runs.')
    : leftVenue === rightVenue
      ? field('data-quality', 'unchanged', `Both runs record ${leftVenue}.`)
      : field('data-quality', 'changed', `Run ${current.id} is ${leftVenue}. Run ${prior.id} is ${rightVenue}.`);
  return [portfolio, signal, regime, exposure, dataQuality];
}

function agentRoom(desk: HiveDesk): AgentCard[] {
  const runId = desk.snapshot.run?.id ?? null;
  const candleCount = Object.values(desk.candles).reduce((sum, chart) => sum + (chart?.candles.length ?? 0), 0);
  const grok = desk.snapshot.votes.find((vote) => vote.voter === 'grok_sentiment');
  return [
    {
      role: 'Data quality',
      status: candleCount > 0 ? 'checked' : 'missing input',
      handoff: 'Indicator calculation',
      output: candleCount > 0
        ? `${candleCount} candles loaded. No order was placed.`
        : 'No candles in this payload. No order was placed.',
      runId,
      skillVersion: SKILL_VERSION,
    },
    {
      role: 'Indicator calculation',
      status: desk.snapshot.indicators.length > 0 ? 'printed' : 'missing input',
      handoff: 'Risk review',
      output: desk.snapshot.indicators.length
        ? `${desk.snapshot.indicators.length} latest prints on ${desk.snapshot.run?.symbol ?? 'the run symbol'}.`
        : 'The snapshot has no indicator rows.',
      runId,
      skillVersion: SKILL_VERSION,
    },
    {
      role: 'Risk review',
      status: desk.snapshot.risk.daily_loss_halt || desk.snapshot.risk.killswitch ? 'halted' : 'clear',
      handoff: 'Backtest review',
      output: `Killswitch ${desk.snapshot.risk.killswitch ? 'on' : 'off'}. Daily halt ${desk.snapshot.risk.daily_loss_halt ? 'on' : 'off'}. This role does not place trades.`,
      runId,
      skillVersion: SKILL_VERSION,
    },
    {
      role: 'Backtest review',
      status: desk.snapshot.run ? 'recorded' : 'missing run',
      handoff: 'Narrative synthesis',
      output: desk.snapshot.run
        ? `Run ${desk.snapshot.run.id} · ${desk.snapshot.run.split ?? 'unsplit'} · ${desk.snapshot.trades.length} closed trades.`
        : 'No run row.',
      runId,
      skillVersion: SKILL_VERSION,
    },
    {
      role: 'Narrative synthesis',
      status: 'stub',
      handoff: 'Audit',
      output: grok
        ? `Grok is a stub at weight ${grok.weight}. ${grok.reason}`
        : 'Grok has no vote row. The narrator is not a live connection.',
      runId,
      skillVersion: SKILL_VERSION,
    },
    {
      role: 'Audit',
      status: 'append-only',
      handoff: 'Ledger',
      output: 'Events below are reconstructed from the ledger payload. Nothing in this room is an execution report.',
      runId,
      skillVersion: SKILL_VERSION,
    },
  ];
}

function auditTrail(desk: HiveDesk): AuditEvent[] {
  const events: AuditEvent[] = [];
  const run = desk.snapshot.run;
  if (run) {
    events.push({
      id: `run-${run.id}`,
      ts: run.created_at,
      kind: 'report',
      detail: `Run ${run.id} ${run.kind} ${run.split ?? ''} ${run.notes ?? ''}`.trim(),
      runId: run.id,
    });
  }
  for (const row of desk.snapshot.indicators) {
    events.push({
      id: `ind-${row.name}`,
      ts: row.ts,
      kind: 'indicator',
      detail: `${row.symbol} ${row.name}=${row.value ?? 'missing'}`,
      runId: run?.id ?? null,
    });
  }
  for (const vote of desk.snapshot.votes) {
    events.push({
      id: `vote-${vote.id}`,
      ts: vote.ts,
      kind: 'signal',
      detail: `${vote.voter} ${vote.direction} weight ${vote.weight} strength ${vote.strength} · ${vote.reason}`,
      runId: vote.run_id,
    });
  }
  if (desk.snapshot.consensus) {
    const row = desk.snapshot.consensus;
    events.push({
      id: `consensus-${row.id}`,
      ts: row.ts,
      kind: 'signal',
      detail: `Consensus ${row.direction} agreement ${row.agreement} gate ${row.threshold}`,
      runId: row.run_id,
    });
  }
  for (const order of desk.orders) {
    events.push({
      id: `order-${order.id}`,
      ts: order.ts,
      kind: 'simulated-fill',
      detail: `Paper order ${order.id} ${order.side} ${order.symbol} qty ${order.qty} @ ${order.price} fee ${order.fee} status ${order.status}`,
      runId: order.run_id,
    });
  }
  for (const event of desk.snapshot.risk.latest_events) {
    events.push({
      id: `risk-${event.id}`,
      ts: event.ts,
      kind: event.kind.includes('halt') ? 'halt' : 'warning',
      detail: `${event.kind}: ${event.reason}`,
      runId: event.run_id,
    });
  }
  return events.sort((a, b) => a.ts.localeCompare(b.ts) || a.id.localeCompare(b.id));
}

function methodology(desk: HiveDesk, portfolio: PortfolioFacts): { label: string; value: string }[] {
  const run = desk.snapshot.run;
  const asOf = desk.snapshot.consensus?.ts ?? desk.snapshot.equity.at(-1)?.ts ?? null;
  const splits = desk.runs.map((item) => `${item.id}:${item.split ?? 'unsplit'}`).join(', ') || 'none';
  return [
    { label: 'Completed bars', value: 'Signals and votes use the completed bar. The engine fills on the next open.' },
    { label: 'Timezone', value: 'UTC. Timestamps in this payload are ISO-8601.' },
    {
      label: 'Costs',
      value: `Mode ${run?.cost_mode ?? 'not on this run'}. Commission ${fmtNum(portfolio.commission)}. Slippage ${fmtNum(portfolio.slippage)}. Fees on loaded orders ${portfolio.fees.toFixed(2)}.`,
    },
    {
      label: 'Sample',
      value: portfolio.sparse
        ? `${portfolio.trades} closed trades. Sparse sample: under ${SPARSE_TRADES} trades.`
        : `${portfolio.trades} closed trades.`,
    },
    { label: 'Windows', value: `Runs in the registry: ${splits}.` },
    { label: 'Freshness', value: asOf ? `Latest completed bar ${asOf}.` : 'No completed-bar timestamp in this payload.' },
    { label: 'Paper versus execution', value: 'These rows are a paper simulation. They are not market executions.' },
  ];
}

function priorRun(desk: HiveDesk): Run | null {
  const current = desk.snapshot.run;
  if (!current) return null;
  const earlier = desk.runs.filter((run) => run.id < current.id);
  if (earlier.length === 0) return null;
  const sameSymbol = earlier.filter((run) => run.symbol && run.symbol === current.symbol);
  const pool = sameSymbol.length ? sameSymbol : earlier;
  return pool[pool.length - 1] ?? null;
}

function compareNumber(
  name: ChangeRow['field'],
  current: number | null | undefined,
  previous: number | null | undefined,
  label: string,
): ChangeRow {
  if (current == null || previous == null || !Number.isFinite(current) || !Number.isFinite(previous)) {
    return field(name, 'missing-input', `${label} One side has no number, so this is not a market change.`);
  }
  if (Math.abs(current - previous) <= 1e-9) {
    return field(name, 'unchanged', `${label} Both read ${current}.`);
  }
  return field(name, 'changed', `${label} ${previous} → ${current}.`);
}

function field(name: ChangeRow['field'], status: ChangeRow['status'], detail: string): ChangeRow {
  return { field: name, status, detail };
}

function lastOverlay(points: { value: number }[] | undefined): number | null {
  if (!points || points.length === 0) return null;
  const value = points[points.length - 1].value;
  return Number.isFinite(value) ? value : null;
}

function realizedVol(candles: readonly CandleBar[] | undefined): number | null {
  if (!candles || candles.length < 3) return null;
  const returns: number[] = [];
  for (let i = 1; i < candles.length; i += 1) {
    const prev = candles[i - 1].close;
    const next = candles[i].close;
    if (prev > 0 && Number.isFinite(prev) && Number.isFinite(next)) returns.push(next / prev - 1);
  }
  if (returns.length < 2) return null;
  const mean = returns.reduce((sum, value) => sum + value, 0) / returns.length;
  const variance = returns.reduce((sum, value) => sum + (value - mean) ** 2, 0) / (returns.length - 1);
  return Math.sqrt(variance) * Math.sqrt(24 * 365);
}

function alignReturns(left: readonly CandleBar[], right: readonly CandleBar[]): { returnsA: number[]; returnsB: number[]; asOf: string | null } {
  const rightClose = new Map(right.map((bar) => [bar.ts, bar.close]));
  const shared = left.filter((bar) => rightClose.has(bar.ts));
  const returnsA: number[] = [];
  const returnsB: number[] = [];
  for (let i = 1; i < shared.length; i += 1) {
    const a0 = shared[i - 1].close;
    const a1 = shared[i].close;
    const b0 = rightClose.get(shared[i - 1].ts) ?? 0;
    const b1 = rightClose.get(shared[i].ts) ?? 0;
    if (a0 > 0 && b0 > 0) {
      returnsA.push(a1 / a0 - 1);
      returnsB.push(b1 / b0 - 1);
    }
  }
  return { returnsA, returnsB, asOf: shared.at(-1)?.ts ?? null };
}

function pearson(xs: number[], ys: number[]): number | null {
  const n = Math.min(xs.length, ys.length);
  if (n < 3) return null;
  let sumX = 0;
  let sumY = 0;
  for (let i = 0; i < n; i += 1) {
    sumX += xs[i];
    sumY += ys[i];
  }
  const meanX = sumX / n;
  const meanY = sumY / n;
  let num = 0;
  let dx = 0;
  let dy = 0;
  for (let i = 0; i < n; i += 1) {
    const a = xs[i] - meanX;
    const b = ys[i] - meanY;
    num += a * b;
    dx += a * a;
    dy += b * b;
  }
  if (dx === 0 || dy === 0) return null;
  return num / Math.sqrt(dx * dy);
}

function numberParam(params: Record<string, unknown>, key: string): number | null {
  const value = params[key];
  return typeof value === 'number' && Number.isFinite(value) ? value : null;
}

function fmtNum(value: number | null): string {
  return value == null ? 'not on this run' : value.toString();
}
