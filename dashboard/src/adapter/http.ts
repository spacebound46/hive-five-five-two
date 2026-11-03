import type {
  BenchmarkResponse,
  ConsensusResponse,
  EquityResponse,
  Health,
  HiveDesk,
  CandleChart,
  IndicatorsResponse,
  Meta,
  OrdersResponse,
  PositionsResponse,
  RiskState,
  Run,
  Snapshot,
  TradesResponse,
  VotesResponse,
} from '../types/hive';
import { CHART_SYMBOLS } from '../types/hive';

export interface HiveEndpoints {
  health: string;
  meta: string;
  runs: string;
  equity: string;
  trades: string;
  orders: string;
  positions: string;
  votes: string;
  consensus: string;
  risk: string;
  indicators: (symbol: string) => string;
  benchmark: string;
  snapshot: string;
  stream: string;
  ws: string;
  candles: (symbol: string, timeframe?: string, limit?: number) => string;
}

export function hiveEndpoints(baseUrl: string, runId?: number): HiveEndpoints {
  const root = baseUrl.replace(/\/$/, '');
  const wsRoot = root.replace(/^http/i, 'ws');
  const q = runId == null ? '' : `?run_id=${runId}`;
  return {
    health: `${root}/api/v1/health`,
    meta: `${root}/api/v1/meta`,
    runs: `${root}/api/v1/runs`,
    equity: `${root}/api/v1/equity${q}`,
    trades: `${root}/api/v1/trades${q}`,
    orders: `${root}/api/v1/orders${q}`,
    positions: `${root}/api/v1/positions${q}`,
    votes: `${root}/api/v1/votes/latest${q}`,
    consensus: `${root}/api/v1/consensus/latest${q}`,
    risk: `${root}/api/v1/risk${q}`,
    indicators: (symbol: string) =>
      `${root}/api/v1/indicators/${symbol
        .split('/')
        .map((part) => encodeURIComponent(part))
        .join('/')}${q}`,
    benchmark: `${root}/api/v1/benchmark${q}`,
    snapshot: `${root}/api/v1/snapshot${q}`,
    stream: `${root}/api/v1/stream${q}`,
    ws: `${wsRoot}/api/v1/ws${q}`,
    candles: (symbol: string, timeframe = '1h', limit = 300) => {
      const path = symbol.split('/').map((part) => encodeURIComponent(part)).join('/');
      const run = runId == null ? '' : `&run_id=${runId}`;
      return `${root}/api/v1/candles/${path}?timeframe=${timeframe}&limit=${limit}${run}`;
    },
  };
}

export class HiveApiError extends Error {
  constructor(
    message: string,
    readonly url: string,
    readonly status: number | null,
  ) {
    super(message);
    this.name = 'HiveApiError';
  }
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return Boolean(value) && typeof value === 'object' && !Array.isArray(value);
}

export function parseHealth(input: unknown): Health {
  if (!isRecord(input) || typeof input.ok !== 'boolean' || typeof input.mode !== 'string') {
    throw new HiveApiError('Health payload was not recognized', '', null);
  }
  return input as unknown as Health;
}

export function parseMeta(input: unknown): Meta {
  const health = parseHealth(input);
  if (!isRecord(input) || typeof input.service !== 'string') {
    throw new HiveApiError('Meta payload was not recognized', '', null);
  }
  return { ...health, service: input.service, version: String(input.version ?? '') };
}

export function parseRuns(input: unknown): Run[] {
  if (!isRecord(input) || !Array.isArray(input.runs)) {
    throw new HiveApiError('Runs payload was not recognized', '', null);
  }
  return input.runs as Run[];
}

export function parseSnapshot(input: unknown): Snapshot {
  if (!isRecord(input) || !isRecord(input.meta) || !isRecord(input.risk)) {
    throw new HiveApiError('Snapshot is missing meta or risk', '', null);
  }
  if (!Array.isArray(input.equity) || !Array.isArray(input.trades) || !Array.isArray(input.votes)) {
    throw new HiveApiError('Snapshot is missing equity, trades, or votes', '', null);
  }
  if (!Array.isArray(input.open_positions) || !Array.isArray(input.indicators)) {
    throw new HiveApiError('Snapshot is missing open_positions or indicators', '', null);
  }
  return input as unknown as Snapshot;
}

export function parseBenchmark(input: unknown): BenchmarkResponse {
  if (!isRecord(input) || !isRecord(input.benchmark)) {
    throw new HiveApiError('Benchmark payload was not recognized', '', null);
  }
  return input as unknown as BenchmarkResponse;
}

export function parseCandles(input: unknown): CandleChart {
  if (!isRecord(input) || !Array.isArray(input.candles) || !isRecord(input.overlays) || !Array.isArray(input.markers)) {
    throw new HiveApiError('Candles payload was not recognized', '', null);
  }
  return input as unknown as CandleChart;
}

export function parseOrders(input: unknown): OrdersResponse {
  if (!isRecord(input) || !Array.isArray(input.orders)) {
    throw new HiveApiError('Orders payload was not recognized', '', null);
  }
  return input as unknown as OrdersResponse;
}

async function fetchJson(url: string): Promise<{ status: number; body: unknown }> {
  const response = await fetch(url, { signal: AbortSignal.timeout(8000) });
  const text = await response.text();
  let body: unknown = null;
  if (text) {
    try {
      body = JSON.parse(text);
    } catch {
      throw new HiveApiError(`Response from ${url} was not JSON`, url, response.status);
    }
  }
  return { status: response.status, body };
}

async function fetchOk(url: string): Promise<unknown> {
  const { status, body } = await fetchJson(url);
  if (status < 200 || status >= 300) {
    throw new HiveApiError(`Engine returned ${status} for ${url}`, url, status);
  }
  return body;
}

async function assemble(baseUrl: string, runId?: number): Promise<Snapshot> {
  const endpoints = hiveEndpoints(baseUrl, runId);
  const [meta, runs, equity, trades, positions, votes, consensus, risk] = await Promise.all([
    fetchOk(endpoints.meta).then(parseMeta),
    fetchOk(endpoints.runs).then(parseRuns),
    fetchOk(endpoints.equity) as Promise<EquityResponse>,
    fetchOk(endpoints.trades) as Promise<TradesResponse>,
    fetchOk(endpoints.positions) as Promise<PositionsResponse>,
    fetchOk(endpoints.votes) as Promise<VotesResponse>,
    fetchOk(endpoints.consensus) as Promise<ConsensusResponse>,
    fetchOk(endpoints.risk) as Promise<RiskState>,
  ]);
  const run = runs.find((item) => item.id === (equity.run_id ?? runs[runs.length - 1]?.id)) ?? runs[runs.length - 1] ?? null;
  const symbol = run?.symbol;
  const indicators = symbol
    ? ((await fetchOk(endpoints.indicators(symbol))) as IndicatorsResponse).indicators
    : [];
  return parseSnapshot({
    meta: { mode: meta.mode, paper_only: meta.paper_only, live_orders_enabled: meta.live_orders_enabled },
    run,
    equity: equity.equity,
    trades: trades.trades,
    open_positions: positions.positions,
    votes: votes.votes,
    consensus: consensus.consensus,
    risk,
    indicators,
  });
}

export async function fetchDesk(baseUrl: string, runId?: number): Promise<HiveDesk> {
  const endpoints = hiveEndpoints(baseUrl, runId);
  let snapshot: Snapshot;
  try {
    const { status, body } = await fetchJson(endpoints.snapshot);
    if (status === 404) snapshot = await assemble(baseUrl, runId);
    else if (status < 200 || status >= 300) {
      throw new HiveApiError(`Engine returned ${status} for ${endpoints.snapshot}`, endpoints.snapshot, status);
    } else snapshot = parseSnapshot(body);
  } catch (error) {
    if (error instanceof HiveApiError && error.status === 404) snapshot = await assemble(baseUrl, runId);
    else throw error;
  }
  const [runs, orders, benchmark, candlePairs] = await Promise.all([
    fetchOk(endpoints.runs).then(parseRuns),
    fetchOk(endpoints.orders).then(parseOrders),
    fetchOk(endpoints.benchmark).then(parseBenchmark),
    Promise.all(
      CHART_SYMBOLS.map(async (symbol) => {
        try {
          const chart = parseCandles(await fetchOk(endpoints.candles(symbol)));
          return [symbol, chart] as const;
        } catch {
          return [symbol, null] as const;
        }
      }),
    ),
  ]);
  const candles: HiveDesk['candles'] = {};
  for (const [symbol, chart] of candlePairs) {
    if (chart) candles[symbol] = chart;
  }
  return { snapshot, runs, orders: orders.orders, benchmark, candles };
}

export function createHttpAdapter(baseUrl: string, runId?: number) {
  const endpoints = hiveEndpoints(baseUrl, runId);
  return {
    mode: 'live' as const,
    baseUrl,
    getDesk(): Promise<HiveDesk> {
      return fetchDesk(baseUrl, runId);
    },
    subscribe(onSnapshot: (snapshot: Snapshot) => void): () => void {
      let closed = false;
      let socket: WebSocket | null = null;
      let source: EventSource | null = null;
      let retry = 0;
      let sawSocketMessage = false;

      const openStream = () => {
        if (closed || source || typeof EventSource === 'undefined') return;
        source = new EventSource(endpoints.stream);
        source.addEventListener('snapshot', (event) => {
          try {
            onSnapshot(parseSnapshot(JSON.parse((event as MessageEvent).data)));
          } catch {
            /* ignore a bad frame */
          }
        });
      };

      const connect = () => {
        if (closed || typeof WebSocket === 'undefined') {
          openStream();
          return;
        }
        socket = new WebSocket(endpoints.ws);
        socket.onmessage = (event) => {
          sawSocketMessage = true;
          try {
            onSnapshot(parseSnapshot(JSON.parse(String(event.data))));
          } catch {
            /* ignore a bad frame */
          }
        };
        socket.onerror = () => {
          socket?.close();
        };
        socket.onclose = () => {
          if (closed) return;
          if (!sawSocketMessage) openStream();
          retry = window.setTimeout(connect, 4000);
        };
      };

      connect();
      return () => {
        closed = true;
        window.clearTimeout(retry);
        socket?.close();
        source?.close();
      };
    },
  };
}
