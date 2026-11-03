import type { EquityPoint, Trade } from '../types/hive';

export interface CurveStats {
  paperReturn: number;
  benchmarkReturn: number | null;
  excess: number | null;
  maxDrawdown: number;
  sharpe: number | null;
  endingEquity: number;
  startingEquity: number;
}

export function barHoursFromTimeframe(timeframe: string | null | undefined): number {
  if (!timeframe) return 1;
  const match = /^(\d+)([mhd])$/i.exec(timeframe.trim());
  if (!match) return 1;
  const count = Number(match[1]);
  const unit = match[2].toLowerCase();
  if (unit === 'm') return count / 60;
  if (unit === 'h') return count;
  return count * 24;
}

/** Paper curve versus the buy-and-hold marks stored on each equity row. */
export function curveStats(equity: readonly EquityPoint[], barHours = 1): CurveStats {
  const first = equity[0];
  const last = equity[equity.length - 1];
  const startingEquity = first?.equity ?? 0;
  const endingEquity = last?.equity ?? 0;
  const paperReturn = startingEquity > 0 ? endingEquity / startingEquity - 1 : 0;
  const bench0 = first?.benchmark;
  const bench1 = last?.benchmark;
  const benchmarkReturn = bench0 != null && bench1 != null && bench0 > 0 ? bench1 / bench0 - 1 : null;

  let peak = -Infinity;
  let maxDrawdown = 0;
  const returns: number[] = [];
  for (let i = 0; i < equity.length; i += 1) {
    peak = Math.max(peak, equity[i].equity);
    if (peak > 0) maxDrawdown = Math.min(maxDrawdown, equity[i].equity / peak - 1);
    if (i > 0 && equity[i - 1].equity > 0) {
      returns.push(equity[i].equity / equity[i - 1].equity - 1);
    }
  }

  let sharpe: number | null = null;
  if (returns.length > 1) {
    const mean = returns.reduce((sum, value) => sum + value, 0) / returns.length;
    const variance = returns.reduce((sum, value) => sum + (value - mean) ** 2, 0) / (returns.length - 1);
    const stdev = Math.sqrt(variance);
    const periods = (24 * 365) / Math.max(barHours, 1 / 24);
    sharpe = stdev === 0 ? null : (mean / stdev) * Math.sqrt(periods);
  }

  return {
    paperReturn,
    benchmarkReturn,
    excess: benchmarkReturn == null ? null : paperReturn - benchmarkReturn,
    maxDrawdown,
    sharpe,
    endingEquity,
    startingEquity,
  };
}

export function closedWinRate(trades: readonly Trade[]): number | null {
  if (trades.length === 0) return null;
  const wins = trades.filter((trade) => trade.pnl > 0).length;
  return wins / trades.length;
}
