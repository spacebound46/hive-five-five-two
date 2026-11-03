import { clock, pct, px, qty, signedUsd } from '../adapter/format';
import type { Order, Position, Run, RunSplit, Trade } from '../types/hive';

export function PositionsPanel({ positions }: { positions: readonly Position[] }) {
  return (
    <section className="glass flex h-full min-h-0 flex-col px-3 py-3">
      <div className="flex items-center justify-between">
        <h2 className="kicker">Open paper</h2>
        <span className="mono text-[10px] text-mute">{positions.length === 0 ? 'flat' : `${positions.length} open`}</span>
      </div>
      <div className="scroll-y mt-2">
        {positions.length === 0 && <p className="py-6 text-center text-[13px] text-mute">Flat. No open paper position.</p>}
        {positions.map((position) => (
          <article key={position.id} className="border-b border-gold/10 py-2 last:border-0">
            <div className="flex items-baseline justify-between">
              <div className="font-display text-[16px] font-semibold">
                {position.symbol} <span className="text-[11px] tracking-[0.14em] text-mint">{position.status.toUpperCase()}</span>
              </div>
              <div className="mono text-[12px]">qty {qty(position.qty)}</div>
            </div>
            <div className="mt-1 grid grid-cols-2 gap-x-3 text-[11px] text-mute">
              <span>Entry <b className="mono font-medium text-paper">{px(position.symbol, position.entry_price)}</b></span>
              <span className="text-right">Stop <b className="mono font-medium text-paper">{position.stop == null ? '—' : px(position.symbol, position.stop)}</b></span>
              <span className="col-span-2">Opened <b className="mono font-medium text-paper">{clock(position.entry_time)}</b></span>
            </div>
          </article>
        ))}
      </div>
    </section>
  );
}

export function TradeTape({ trades, orders }: { trades: readonly Trade[]; orders: readonly Order[] }) {
  const rows = [...orders].reverse();
  return (
    <section className="glass flex h-full min-h-0 flex-col px-3 py-3">
      <div className="flex items-center justify-between">
        <h2 className="kicker">Paper orders</h2>
        <span className="mono text-[10px] text-mute">{orders.length} fills · {trades.length} closed</span>
      </div>
      <div className="scroll-y mt-1">
        {rows.map((order) => {
          const closed = trades.find((trade) => trade.exit_time === order.ts || trade.entry_time === order.ts);
          const pnl = order.side === 'sell' ? closed?.pnl : null;
          return (
            <div key={order.id} className="grid grid-cols-[74px_52px_36px_1fr_auto] items-baseline gap-2 border-b border-gold/10 py-1.5 text-[11px]">
              <span className="mono text-mute">{clock(order.ts)}</span>
              <span className="truncate font-display font-semibold">{order.symbol.split('/')[0]}</span>
              <span className={order.side === 'buy' ? 'text-gold-bright' : 'text-cyan'}>{order.side.toUpperCase()}</span>
              <span className="mono">{px(order.symbol, order.price)}</span>
              <span className={`mono ${pnl == null ? 'text-mute' : pnl >= 0 ? 'text-mint' : 'text-rose'}`}>
                {pnl == null ? order.reason : signedUsd(pnl)}
              </span>
            </div>
          );
        })}
      </div>
    </section>
  );
}

const SPLIT: Record<string, { label: string; className: string }> = {
  walkforward_oos: { label: 'OUT OF SAMPLE', className: 'badge-oos' },
  test: { label: 'OUT OF SAMPLE', className: 'badge-oos' },
  validation: { label: 'OUT OF SAMPLE', className: 'badge-oos' },
  full: { label: 'IN-SAMPLE', className: 'badge-in' },
  train: { label: 'IN-SAMPLE', className: 'badge-in' },
  demo: { label: 'DEMO', className: 'badge-walk' },
};

export function splitBadge(split: RunSplit | string | null): { label: string; className: string } {
  if (!split) return { label: 'UNSPLIT', className: 'badge-done' };
  return SPLIT[split] ?? { label: split.toUpperCase(), className: 'badge-done' };
}

export function Ledger({ runs, activeRunId }: { runs: readonly Run[]; activeRunId: number | null }) {
  return (
    <section className="glass flex h-full min-h-0 flex-col px-3 py-3">
      <div className="flex items-center justify-between gap-2">
        <h2 className="kicker">Run registry</h2>
        <span className="mono text-[10px] text-mute">{runs.length} runs</span>
      </div>
      <div className="scroll-y mt-1">
        {runs.map((run) => {
          const badge = splitBadge(run.split);
          const metrics = run.metrics;
          return (
            <article key={run.id} className="border-b border-gold/10 py-2 last:border-0">
              <div className="flex flex-wrap items-center gap-1.5">
                <span className="mono text-[10px] text-gold">#{run.id}</span>
                <span className={`badge ${badge.className}`}>{badge.label}</span>
                <span className="badge badge-done">{String(run.kind).toUpperCase()}</span>
                {run.id === activeRunId && <span className="badge badge-walk">ON THE CURVE</span>}
              </div>
              <h3 className="mt-1 font-display text-[14px] font-semibold leading-tight">
                {run.symbol ?? '—'} · {run.timeframe ?? ''}
              </h3>
              <p className="mt-0.5 text-[12px] leading-snug text-mute">{run.notes}</p>
              <div className="mono mt-1 flex flex-wrap gap-x-3 text-[10px] text-paper/80">
                <span>ret {metrics?.total_return == null ? '—' : pct(metrics.total_return)}</span>
                <span>hold {metrics?.buy_hold_price_return == null ? '—' : pct(metrics.buy_hold_price_return)}</span>
                <span>dd {metrics?.max_drawdown == null ? '—' : pct(metrics.max_drawdown)}</span>
                <span>sharpe {metrics?.sharpe == null ? '—' : metrics.sharpe.toFixed(2)}</span>
              </div>
            </article>
          );
        })}
      </div>
    </section>
  );
}
