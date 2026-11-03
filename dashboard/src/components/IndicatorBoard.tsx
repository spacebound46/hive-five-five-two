import { indicatorLabel, px } from '../adapter/format';
import type { IndicatorReading } from '../types/hive';

const PRICE_NAMES = new Set(['ema_50', 'ema_200', 'atr']);

export function IndicatorBoard({
  rows,
  symbol,
}: {
  rows: readonly IndicatorReading[];
  symbol: string;
}) {
  return (
    <section className="glass flex h-full min-h-0 flex-col px-3 py-3">
      <div className="flex items-center justify-between">
        <h2 className="kicker">Latest prints</h2>
        <span className="mono text-[10px] text-mute">{symbol || '—'}</span>
      </div>
      <p className="mt-1 text-[11px] leading-snug text-mute">
        The ledger publishes the latest indicator values, not a candle series.
      </p>
      <div className="scroll-y mt-2 grid grid-cols-2 gap-2">
        {rows.length === 0 && <p className="col-span-2 py-4 text-center text-[13px] text-mute">No indicator rows.</p>}
        {rows.map((row) => (
          <div key={`${row.name}-${row.ts}`} className="rounded-xl border border-white/5 bg-black/20 px-2.5 py-2">
            <div className="text-[10px] uppercase tracking-[0.14em] text-mute">{indicatorLabel(row.name)}</div>
            <div className="mono text-[16px] text-cyan">
              {row.value == null ? '—' : PRICE_NAMES.has(row.name) ? px(row.symbol, row.value) : row.value.toFixed(2)}
            </div>
          </div>
        ))}
      </div>
    </section>
  );
}
