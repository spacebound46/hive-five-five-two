import { useEffect, useMemo, useState } from 'react';
import { ownerCells } from './adapter/owners';
import { useHiveDesk } from './hooks/useHiveSnapshot';
import { ParticleField, Texture } from './components/ParticleField';
import { TopBar } from './components/TopBar';
import { HiveStage } from './components/HiveStage';
import { ConsensusGauge } from './components/ConsensusGauge';
import { RiskShield } from './components/RiskShield';
import { EquityChart } from './components/EquityChart';
import { IndicatorBoard } from './components/IndicatorBoard';
import { PriceChart } from './components/PriceChart';
import { Ledger, PositionsPanel, TradeTape } from './components/BookPanels';
import { NarratorTicker, ledgerLines } from './components/Narrator';
import { Showcase } from './components/Showcase';
import { DecisionFlow } from './components/DecisionFlow';
import { ResearchFooter, ResearchSurface } from './components/ResearchSurface';

function readParams(): URLSearchParams {
  return new URLSearchParams(window.location.search);
}

function writeParams(mutate: (params: URLSearchParams) => void) {
  const url = new URL(window.location.href);
  mutate(url.searchParams);
  window.history.replaceState({}, '', url);
}

export default function App() {
  const params = useMemo(() => readParams(), []);
  const { desk, error, status, source } = useHiveDesk({ mode: params.get('mode') ?? undefined });
  const [showcase, setShowcase] = useState(params.get('showcase') === '1');
  const [flow, setFlow] = useState(params.get('view') === 'flow');
  const [activeOwner, setActiveOwner] = useState('manus');
  const lockedSlide = params.get('slide');
  const cells = useMemo(() => (desk ? ownerCells(desk.snapshot.votes) : []), [desk]);
  const cell = cells.find((item) => item.owner === activeOwner) ?? cells[0];

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      const tag = (event.target as HTMLElement | null)?.tagName;
      if (tag === 'INPUT' || tag === 'TEXTAREA') return;
      if (event.key.toLowerCase() === 's' && !event.metaKey && !event.ctrlKey && !event.altKey) {
        setShowcase((current) => !current);
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, []);

  useEffect(() => {
    writeParams((next) => {
      if (showcase) next.set('showcase', '1');
      else next.delete('showcase');
      if (flow) next.set('view', 'flow');
      else next.delete('view');
    });
  }, [showcase, flow]);

  const chip = source === 'demo' ? 'DEMO DATA' : desk?.snapshot.meta.mode === 'demo' ? 'DEMO LEDGER' : null;
  const illustrative = source === 'demo' || desk?.snapshot.meta.mode === 'demo';

  return (
    <>
      <ParticleField />
      <Texture />
      <div className="shell">
        <TopBar
          status={status}
          desk={desk}
          chip={chip}
          showcase={showcase}
          onShowcase={() => setShowcase((current) => !current)}
          flow={flow}
          onFlow={() => setFlow((current) => !current)}
        />
        <div className="stage-scroll">
        {!desk && <Boot error={error} status={status} />}
        {desk && showcase && (
          <Showcase
            desk={desk}
            cells={cells}
            activeOwner={cell?.owner ?? 'manus'}
            onSelect={setActiveOwner}
            initialSlide={lockedSlide}
            demo={Boolean(illustrative && source === 'demo')}
            onExit={() => setShowcase(false)}
          />
        )}
        {desk && !showcase && flow && (
          <DecisionFlow desk={desk} sampleFeed={source === 'demo' || desk.snapshot.meta.mode === 'demo'} />
        )}
        {desk && !showcase && !flow && (
          <>
            <main className="deck" data-screen="hero">
              <div className="cell-left flex min-h-0 flex-col gap-2.5">
                <ConsensusGauge consensus={desk.snapshot.consensus} cell={cell} />
                <div className="min-h-[220px] flex-1">
                  <RiskShield risk={desk.snapshot.risk} exposure={desk.snapshot.run?.metrics?.exposure ?? null} />
                </div>
              </div>
              <div className="cell-hive">
                <HiveStage
                  cells={cells}
                  consensus={desk.snapshot.consensus}
                  activeOwner={cell?.owner ?? 'manus'}
                  onSelect={setActiveOwner}
                />
              </div>
              <div className="cell-right grid min-h-0 grid-rows-2 gap-2.5">
                <EquityChart
                  equity={desk.snapshot.equity}
                  run={desk.snapshot.run}
                  benchmark={desk.benchmark.benchmark}
                  demo={source === 'demo'}
                />
                <IndicatorBoard rows={desk.snapshot.indicators} symbol={desk.snapshot.run?.symbol ?? ''} />
              </div>
              <div className="cell-chart">
                <PriceChart charts={desk.candles} />
              </div>
              <div className="cell-book grid min-h-0 grid-rows-[auto_minmax(0,1fr)_minmax(0,1fr)] gap-2.5">
                <PositionsPanel positions={desk.snapshot.open_positions} />
                <TradeTape trades={desk.snapshot.trades} orders={desk.orders} />
                <Ledger runs={desk.runs} activeRunId={desk.snapshot.run?.id ?? null} />
              </div>
            </main>
            <NarratorTicker lines={ledgerLines(desk)} demo={source === 'demo'} />
            <ResearchSurface desk={desk} illustrative={Boolean(illustrative)} />
          </>
        )}
        <ResearchFooter />
        </div>
      </div>
    </>
  );
}

function Boot({ error, status }: { error: string | null; status: string }) {
  return (
    <main className="grid min-h-0 place-items-center px-6">
      <section className="glass max-w-lg px-6 py-7 text-center">
        <div className="kicker">{error ? 'Engine unreachable' : 'Waking the hive'}</div>
        <h1 className="mt-3 font-display text-3xl font-semibold">
          {error ? 'No numbers were invented.' : 'Paper book loading.'}
        </h1>
        <p className="mt-3 text-[14px] leading-relaxed text-mute">
          {error
            ? `${error} Demo data was not substituted for a failed live feed. Set VITE_HIVE_MODE=demo to open the labeled seed, or run hive serve --demo and set VITE_HIVE_MODE=live.`
            : 'Asking the ledger for a paper snapshot.'}
        </p>
        <p className="mono mt-4 text-[11px] uppercase tracking-[0.16em] text-gold">{status}</p>
      </section>
    </main>
  );
}
