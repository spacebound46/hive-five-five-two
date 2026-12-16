import { useEffect, useState } from 'react';
import { pct } from '../adapter/format';
import type { FeedStatus, HiveDesk } from '../types/hive';

interface Props {
  status: FeedStatus;
  desk: HiveDesk | null;
  chip: string | null;
  showcase: boolean;
  onShowcase: () => void;
  flow: boolean;
  onFlow: () => void;
}

function useClock(): string {
  const [now, setNow] = useState(() => new Date());
  useEffect(() => {
    const id = window.setInterval(() => setNow(new Date()), 1000);
    return () => window.clearInterval(id);
  }, []);
  return `${now.toISOString().slice(11, 19)} UTC`;
}

const STATUS_WORD: Record<FeedStatus, string> = {
  demo: 'DEMO FEED',
  live: 'ENGINE FEED',
  connecting: 'CONNECTING',
  offline: 'ENGINE OFFLINE',
};

export function TopBar({ status, desk, chip, showcase, onShowcase, flow, onFlow }: Props) {
  const clock = useClock();
  const run = desk?.snapshot.run;
  const bench = desk?.benchmark.benchmark;
  const asOf = desk?.snapshot.consensus?.ts ?? desk?.snapshot.equity.at(-1)?.ts ?? null;
  const sourceName = desk?.candles['BTC/USD']?.source ?? run?.venue ?? 'not loaded';
  const venue = run?.venue ?? desk?.candles['BTC/USD']?.venue ?? 'not loaded';
  return (
    <header data-section="header-safety">
      <div className="flex flex-wrap items-center gap-x-3 gap-y-2 px-3 pb-1 pt-3">
      <div className="flex items-center gap-2">
        <svg width="22" height="22" viewBox="0 0 32 32" aria-hidden="true">
          <polygon points="16,2 29,9.5 29,22.5 16,30 3,22.5 3,9.5" fill="none" stroke="#e7b15a" strokeWidth="1.6" />
          <polygon points="16,9 22,12.2 22,19.8 16,23 10,19.8 10,12.2" fill="rgba(231,177,90,0.25)" />
        </svg>
        <div>
          <div className="font-display text-[18px] font-bold leading-none tracking-[0.18em]">HIVE</div>
          <div className="text-[10px] uppercase tracking-[0.18em] text-mute">Paper research</div>
        </div>
      </div>
      <div className="paper-badge" title="No exchange, broker, or prediction-market orders are placed">
        <i />
        PAPER ONLY
      </div>
      {chip && (
        <div className="demo-chip" title="These rows are a seeded ledger, not a result.">
          {chip}
        </div>
      )}
      {desk && (
        <div className="hidden items-center gap-3 lg:flex">
          <span className="mono text-[11px] text-paper">{run?.symbol ?? '—'}</span>
          <span className="mono text-[11px] text-gold-bright">
            paper {bench?.total_return == null ? '—' : pct(bench.total_return)}
          </span>
          <span className="mono text-[11px] text-cyan">
            hold {bench?.buy_hold_price_return == null ? '—' : pct(bench.buy_hold_price_return)}
          </span>
        </div>
      )}
      <div className="ml-auto flex items-center gap-3">
        <div className="hidden text-right sm:block">
          <div className="mono text-[12px] text-paper">{clock}</div>
          <div className="mono text-[10px] text-mute">
            {STATUS_WORD[status]}
            {asOf ? ` · data ${asOf.slice(5, 16).replace('T', ' ')}` : ''}
          </div>
        </div>
        <button type="button" className="btn" onClick={onFlow} aria-pressed={flow}>
          {flow ? 'Desk' : 'Flow'}
        </button>
        <button type="button" className="btn" onClick={onShowcase} aria-pressed={showcase}>
          {showcase ? 'Exit showcase' : 'Showcase'}
        </button>
      </div>
      </div>
      <div className="safety-strip">
        <span>Run {run?.id ?? '—'}</span>
        <span>Completed bar {asOf ? `${asOf} UTC` : '—'}</span>
        <span>Timezone UTC</span>
        <span>Data {venue} · {sourceName}</span>
        <span>No exchange, broker, or prediction-market orders are placed.</span>
      </div>
    </header>
  );
}
