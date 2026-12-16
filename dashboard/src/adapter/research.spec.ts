import { describe, expect, it } from 'vitest';
import { agreementOf } from './agreement';
import { buildDemoDesk } from './mock';
import { ownerCells } from './owners';
import { CRYPTO_SET, ETF_BASKET, RESEARCH_FOOTER, buildResearch } from './research';

describe('research surface', () => {
  const desk = buildDemoDesk();
  const view = buildResearch(desk, true);

  it('keeps crew and weight-zero voters out of the agreement', () => {
    const cells = ownerCells(desk.snapshot.votes);
    const crew = cells.filter((cell) => cell.crew);
    expect(crew.map((cell) => cell.name)).toEqual(['Vibe', 'Rooster']);
    expect(crew.every((cell) => cell.weight === 0 && cell.votes.length === 0)).toBe(true);
    const score = agreementOf(desk.snapshot.votes, 0.6);
    expect(score.agreement).toBeCloseTo(2 / 3, 8);
    expect(score.totalWeight).toBe(3);
    const stubs = cells.filter((cell) => cell.owner === 'kronos' || cell.owner === 'grok');
    expect(stubs.every((cell) => cell.probation && cell.weight === 0)).toBe(true);
    expect(stubs.find((cell) => cell.owner === 'kronos')?.reason.toLowerCase()).toContain('stub');
    expect(stubs.find((cell) => cell.owner === 'grok')?.reason.toLowerCase()).toContain('stub');
  });

  it('lists the spec universe and does not invent ETF numbers', () => {
    expect(view.universe.map((row) => row.label)).toEqual([...ETF_BASKET, ...CRYPTO_SET.map((item) => item.label)]);
    const etf = view.universe.filter((row) => row.family === 'etf');
    expect(etf.every((row) => row.dataQuality === 'missing' && row.artifact)).toBe(true);
    expect(etf.every((row) => row.regime == null && row.signal == null && row.volatility == null)).toBe(true);
    const btc = view.universe.find((row) => row.symbol === 'BTC/USD');
    expect(btc?.dataQuality).toBe('demo');
    expect(btc?.signal).toBe('long');
    expect(btc?.volatility).not.toBeNull();
  });

  it('separates a real registry change from a missing vote tape', () => {
    const byField = Object.fromEntries(view.changes.map((row) => [row.field, row]));
    expect(byField.portfolio.status).toBe('changed');
    expect(byField.signal.status).toBe('missing-input');
    expect(byField.regime.status).toBe('missing-input');
    expect(byField['data-quality'].status).toBe('changed');
    expect(view.correlation.pairs).toHaveLength(3);
    expect(view.correlation.observations).toBeGreaterThan(10);
    expect(view.correlation.asOf).toBeTruthy();
    expect(view.portfolio.sparse).toBe(true);
    expect(view.portfolio.trades).toBe(desk.snapshot.trades.length);
    expect(view.agents.map((agent) => agent.role)).toEqual([
      'Data quality',
      'Indicator calculation',
      'Risk review',
      'Backtest review',
      'Narrative synthesis',
      'Audit',
    ]);
    const room = view.agents.map((agent) => agent.output).join(' ');
    expect(room.toLowerCase()).not.toContain('placed a trade');
    expect(view.agents.every((agent) => agent.skillVersion.length > 0)).toBe(true);
    expect(view.audit.some((event) => event.kind === 'simulated-fill')).toBe(true);
    expect(RESEARCH_FOOTER).toContain('not investment advice');
  });
});
