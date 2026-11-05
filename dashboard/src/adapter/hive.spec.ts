import { describe, expect, it } from 'vitest';
import { agreementOf } from './agreement';
import { createAdapter, resolveMode } from './createAdapter';
import { hiveEndpoints, parseSnapshot } from './http';
import { curveStats } from './metrics';
import { buildDemoDesk } from './mock';
import { ownerCells } from './owners';

describe('demo desk', () => {
  const desk = buildDemoDesk();
  const { snapshot } = desk;

  it('is deterministic and labeled as a demo ledger', () => {
    expect(buildDemoDesk()).toEqual(desk);
    expect(snapshot.meta).toEqual({ mode: 'demo', paper_only: true, live_orders_enabled: false });
    expect(snapshot.run?.notes?.toLowerCase()).toContain('illustrative');
    expect(snapshot.risk.paper_only).toBe(true);
    expect(snapshot.risk.live_orders_enabled).toBe(false);
    expect('orders' in snapshot).toBe(false);
  });

  it('keeps weight-zero voters out of the agreement', () => {
    const quiet = snapshot.votes.filter((vote) => vote.weight === 0);
    expect(quiet.every((vote) => vote.participates === 0)).toBe(true);
    expect(quiet.map((vote) => vote.owner).sort()).toEqual(
      ['cursor', 'cursor', 'cursor', 'cursor', 'cursor', 'cursor', 'cursor', 'grok', 'kronos'].sort(),
    );
    const score = agreementOf(snapshot.votes, snapshot.consensus?.threshold);
    expect(snapshot.consensus?.direction).toBe('long');
    expect(snapshot.consensus?.agreement).toBeCloseTo(score.agreement, 8);
    expect(score.agreement).toBeCloseTo(2 / 3, 8);
    const cells = ownerCells(snapshot.votes);
    expect(cells.filter((cell) => cell.probation).map((cell) => cell.owner).sort()).toEqual(['cursor', 'grok', 'kronos']);
    expect(cells.filter((cell) => cell.crew).map((cell) => cell.owner)).toEqual(['vibe', 'rooster']);
    expect(cells.filter((cell) => cell.crew).every((cell) => cell.votes.length === 0 && cell.weight === 0)).toBe(true);
    expect(cells.find((cell) => cell.owner === 'cursor')?.votes).toHaveLength(7);
  });

  it('stores a buy-and-hold mark that is not a copy of the paper book', () => {
    expect(snapshot.equity.length).toBeGreaterThan(50);
    expect(snapshot.equity.every((point) => point.benchmark != null)).toBe(true);
    const identical = snapshot.equity.every((point) => point.equity === point.benchmark);
    expect(identical).toBe(false);
    const stats = curveStats(snapshot.equity, 1);
    expect(stats.benchmarkReturn).not.toBeNull();
    expect(stats.excess).toBeLessThan(0);
    expect(desk.benchmark.benchmark.buy_hold_price_return).toBeCloseTo(stats.benchmarkReturn ?? 0, 6);
    expect(desk.benchmark.benchmark.total_return).toBeCloseTo(stats.paperReturn, 6);
    expect(snapshot.run?.id).toBe(3);
    expect(desk.runs.map((run) => run.split)).toEqual(['full', 'walkforward_oos', 'demo']);
  });

  it('ships filled paper orders and an open position, never a live flag', () => {
    expect(desk.orders.length).toBeGreaterThan(0);
    expect(desk.orders.every((order) => order.status === 'filled')).toBe(true);
    expect(snapshot.open_positions[0]?.status).toBe('open');
    expect(snapshot.open_positions[0]?.stop).not.toBeNull();
    expect(snapshot.indicators.map((row) => row.name)).toEqual(
      expect.arrayContaining(['ema_50', 'ema_200', 'rsi', 'atr']),
    );
    expect(snapshot.risk.killswitch).toBe(false);
    expect(snapshot.risk.daily_loss_halt).toBe(false);
    expect(snapshot.risk.halt_limit).toBeCloseTo(0.03);
    const btc = desk.candles['BTC/USD'];
    expect(btc?.candles.length).toBeGreaterThan(50);
    expect(btc?.overlays.ema_50.length).toBeGreaterThan(0);
    expect(btc?.overlays.rsi.every((point) => point.value >= 0 && point.value <= 100)).toBe(true);
    expect(btc?.markers.some((marker) => marker.kind === 'entry')).toBe(true);
    expect(btc?.markers.some((marker) => marker.kind === 'exit')).toBe(true);
    expect(desk.candles['ETH/USD']?.candles.length).toBeGreaterThan(0);
    expect(desk.candles['SOL/USD']?.markers).toEqual([]);
  });
});

describe('engine client', () => {
  it('defaults to demo and can target the engine', () => {
    expect(resolveMode(undefined)).toBe('demo');
    expect(resolveMode('live')).toBe('live');
    expect(createAdapter({ mode: 'demo' }).mode).toBe('demo');
    expect(createAdapter({ mode: 'engine', baseUrl: 'http://127.0.0.1:8000' }).mode).toBe('live');
  });

  it('builds the ledger routes, including a slashed symbol and the sockets', () => {
    const endpoints = hiveEndpoints('http://127.0.0.1:8000/', 3);
    expect(endpoints.health).toBe('http://127.0.0.1:8000/api/v1/health');
    expect(endpoints.votes).toBe('http://127.0.0.1:8000/api/v1/votes/latest?run_id=3');
    expect(endpoints.consensus).toBe('http://127.0.0.1:8000/api/v1/consensus/latest?run_id=3');
    expect(endpoints.indicators('BTC/USD')).toBe('http://127.0.0.1:8000/api/v1/indicators/BTC/USD?run_id=3');
    expect(endpoints.candles('BTC/USD')).toBe('http://127.0.0.1:8000/api/v1/candles/BTC/USD?timeframe=1h&limit=300&run_id=3');
    expect(endpoints.stream).toBe('http://127.0.0.1:8000/api/v1/stream?run_id=3');
    expect(endpoints.ws).toBe('ws://127.0.0.1:8000/api/v1/ws?run_id=3');
    expect(hiveEndpoints('https://engine.example/hive').ws).toBe('wss://engine.example/hive/api/v1/ws');
  });

  it('accepts a snapshot and rejects a fragment', () => {
    const snapshot = buildDemoDesk().snapshot;
    expect(parseSnapshot(snapshot).meta.paper_only).toBe(true);
    expect(() => parseSnapshot({ votes: [] })).toThrow(/missing/i);
  });
});
