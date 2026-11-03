import { useEffect, useMemo, useRef } from 'react';
import { LineStyle, createChart, type UTCTimestamp } from 'lightweight-charts';
import { pct, pp, usd } from '../adapter/format';
import { barHoursFromTimeframe, curveStats } from '../adapter/metrics';
import type { Benchmark, EquityPoint, Run } from '../types/hive';
import { chartOptions } from './chartTheme';

interface Props {
  equity: readonly EquityPoint[];
  run: Run | null;
  benchmark: Benchmark | null;
  demo: boolean;
  tall?: boolean;
}

function unix(ts: string): number {
  return Math.floor(new Date(ts).getTime() / 1000);
}

export function EquityChart({ equity, run, benchmark, demo, tall = false }: Props) {
  const ref = useRef<HTMLDivElement>(null);
  const stats = useMemo(
    () => curveStats(equity, barHoursFromTimeframe(run?.timeframe)),
    [equity, run?.timeframe],
  );
  const hold = benchmark?.buy_hold_price_return ?? stats.benchmarkReturn;
  const paper = benchmark?.total_return ?? stats.paperReturn;
  const excess = hold == null ? null : paper - hold;
  const holdLeads = excess != null && excess < 0;

  useEffect(() => {
    const node = ref.current;
    if (!node || equity.length === 0) return;
    const chart = createChart(node, chartOptions());
    const paperSeries = chart.addAreaSeries({
      lineColor: '#e7b15a',
      topColor: 'rgba(231,177,90,0.32)',
      bottomColor: 'rgba(231,177,90,0.02)',
      lineWidth: 2,
      priceLineVisible: false,
      lastValueVisible: true,
    });
    const bench = chart.addLineSeries({
      color: '#8fd8e6',
      lineWidth: 2,
      lineStyle: LineStyle.Dashed,
      priceLineVisible: false,
      lastValueVisible: true,
    });
    paperSeries.setData(equity.map((point) => ({ time: unix(point.ts) as UTCTimestamp, value: point.equity })));
    bench.setData(
      equity
        .filter((point) => point.benchmark != null)
        .map((point) => ({ time: unix(point.ts) as UTCTimestamp, value: point.benchmark as number })),
    );
    chart.timeScale().fitContent();
    return () => chart.remove();
  }, [equity]);

  return (
    <section className="glass flex h-full min-h-0 flex-col px-3 pb-3 pt-3">
      <div className="flex items-start justify-between gap-3">
        <div>
          <h2 className="kicker">Equity vs buy & hold</h2>
          <p className="mt-1 text-[11px] text-mute">
            {demo ? 'DEMO DATA · ' : ''}
            {run?.symbol ?? 'Ledger'} {run?.timeframe ?? ''}. The hold is the price return on the same bars.
          </p>
        </div>
        <span className="font-display text-[10px] tracking-[0.2em] text-gold/70">PAPER</span>
      </div>
      <div className={`mt-2 grid grid-cols-2 gap-2 ${tall ? 'sm:grid-cols-4' : ''}`}>
        <Stat label="Paper book" value={pct(paper)} tone="text-gold-bright" sub={usd(stats.endingEquity, 0)} />
        <Stat label="Buy & hold" value={hold == null ? '—' : pct(hold)} tone="text-cyan" sub={run?.symbol ?? ''} />
        <Stat
          label={excess == null ? 'Gap' : holdLeads ? 'Hold leads' : 'Paper leads'}
          value={excess == null ? '—' : pp(Math.abs(excess))}
          tone={holdLeads ? 'text-cyan' : 'text-mint'}
          sub="price return"
        />
        <Stat label="Max drawdown" value={pct(stats.maxDrawdown)} tone="text-rose" sub={stats.sharpe == null ? 'Sharpe —' : `Sharpe ${stats.sharpe.toFixed(2)}`} />
      </div>
      <div ref={ref} className="relative mt-2 min-h-[140px] flex-1" />
      <div className="mt-1 flex items-center gap-3 text-[10px] uppercase tracking-[0.14em] text-mute">
        <span className="text-gold-bright">— paper</span>
        <span className="text-cyan">- - hold</span>
        <span className="ml-auto normal-case tracking-normal">{run ? `#${run.id} ${run.split ?? ''}` : ''}</span>
      </div>
      {tall && (
        <p className="mt-2 text-[12px] leading-relaxed text-mute">
          Buy-and-hold price return is last close over first close, minus one. Net hold
          {benchmark?.buy_hold_net_return == null ? ' is blank on this payload.' : ` is ${pct(benchmark.buy_hold_net_return)}.`}
          {' '}Fees are in the paper book.
        </p>
      )}
    </section>
  );
}

function Stat({ label, value, tone, sub }: { label: string; value: string; tone: string; sub: string }) {
  return (
    <div>
      <div className="text-[10px] uppercase tracking-[0.14em] text-mute">{label}</div>
      <div className={`mono text-[18px] leading-tight ${tone}`}>{value}</div>
      <div className="mono text-[10px] text-mute">{sub}</div>
    </div>
  );
}
