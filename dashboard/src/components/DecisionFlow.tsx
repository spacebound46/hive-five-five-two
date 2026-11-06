import { useEffect, useMemo, useState, type KeyboardEvent } from 'react';
import { buildDecisionTrace, linkMayAnimate, type TraceConnection, type TraceNode } from '../adapter/decisionTrace';
import { clock } from '../adapter/format';
import type { HiveDesk } from '../types/hive';

const STAGES = [
  { id: 'signals', label: 'Signals' },
  { id: 'consensus', label: 'Consensus' },
  { id: 'risk', label: 'Risk gate' },
  { id: 'paper', label: 'Paper fill' },
  { id: 'ledger', label: 'Ledger' },
] as const;

const CHIP: Record<TraceConnection, string> = {
  deterministic: 'Rule',
  stub: 'Stub',
  'weight-zero': 'Weight 0',
  crew: 'Crew',
  ledger: 'Ledger',
  missing: 'Missing',
};

function useReducedMotion(): boolean {
  const [reduced, setReduced] = useState(false);
  useEffect(() => {
    const media = window.matchMedia('(prefers-reduced-motion: reduce)');
    const apply = () => setReduced(media.matches);
    apply();
    media.addEventListener('change', apply);
    return () => media.removeEventListener('change', apply);
  }, []);
  return reduced;
}

export function DecisionFlow({ desk, sampleFeed }: { desk: HiveDesk; sampleFeed: boolean }) {
  const trace = useMemo(() => buildDecisionTrace(desk, sampleFeed), [desk, sampleFeed]);
  const [selectedId, setSelectedId] = useState(trace.nodes[0]?.id ?? 'consensus');
  const [paused, setPaused] = useState(false);
  const reduced = useReducedMotion();
  const selected = trace.nodes.find((node) => node.id === selectedId) ?? trace.nodes[0];
  const animate = !reduced && !paused;

  useEffect(() => {
    if (!trace.nodes.some((node) => node.id === selectedId) && trace.nodes[0]) {
      setSelectedId(trace.nodes[0].id);
    }
  }, [trace, selectedId]);

  const onKey = (event: KeyboardEvent<HTMLDivElement>) => {
    const stage = selected?.stage;
    const column = trace.nodes.filter((node) => node.stage === stage);
    const index = column.findIndex((node) => node.id === selected?.id);
    if (event.key === 'ArrowDown' && index >= 0 && index < column.length - 1) {
      event.preventDefault();
      setSelectedId(column[index + 1].id);
    }
    if (event.key === 'ArrowUp' && index > 0) {
      event.preventDefault();
      setSelectedId(column[index - 1].id);
    }
    if (event.key === 'ArrowRight' || event.key === 'ArrowLeft') {
      const stageIndex = STAGES.findIndex((item) => item.id === stage);
      const next = STAGES[stageIndex + (event.key === 'ArrowRight' ? 1 : -1)];
      if (!next) return;
      event.preventDefault();
      const target = trace.nodes.find((node) => node.stage === next.id);
      if (target) setSelectedId(target.id);
    }
  };

  return (
    <section className={`flow-map flex min-h-0 flex-1 flex-col gap-3 p-3 ${paused ? 'flow-paused' : ''}`} aria-label="Decision map">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div className="max-w-3xl">
          <h2 className="font-display text-[22px] font-semibold tracking-wide">Decision map</h2>
          <p className="mt-1 text-[15px] leading-snug text-paper/85">
            Signal, weighted consensus, risk gate, paper fill, ledger. Arrows are ledger matches, not a model thinking out loud.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {trace.sample && (
            <span className="demo-chip" title="Pulses on this map are sample motion">
              DEMO MOTION
            </span>
          )}
          <button type="button" className="btn" aria-pressed={paused} onClick={() => setPaused((current) => !current)}>
            {paused || reduced ? 'Motion off' : 'Pause motion'}
          </button>
        </div>
      </header>
      {reduced && <p className="text-[14px] text-mute">Motion is off because this display asked for reduced motion.</p>}
      <div className="grid min-h-0 flex-1 gap-3 lg:grid-cols-[minmax(0,1.6fr)_minmax(280px,0.7fr)]">
        <div
          className="glass scroll-y grid gap-3 p-3 md:grid-cols-5"
          role="list"
          aria-label="Decision stages"
          onKeyDown={onKey}
        >
          <div className="flex flex-wrap items-center gap-2 md:col-span-5">
            <span className="font-display text-[13px] font-semibold uppercase tracking-[0.16em] text-cyan">Crew · not voters</span>
            {trace.nodes
              .filter((node) => node.connection === 'crew')
              .map((node) => (
                <button
                  key={node.id}
                  type="button"
                  className={`rounded-full border px-3 py-1.5 text-[14px] ${
                    node.id === selected?.id ? 'border-cyan bg-cyan/10' : 'border-cyan/30'
                  }`}
                  aria-pressed={node.id === selected?.id}
                  onClick={() => setSelectedId(node.id)}
                >
                  {node.title}
                </button>
              ))}
          </div>
          {STAGES.map((stage, stageIndex) => (
            <div key={stage.id} className="flex min-w-0 flex-col gap-2" role="listitem">
              <div className="font-display text-[13px] font-semibold uppercase tracking-[0.16em] text-gold">{stage.label}</div>
              {stageIndex > 0 && <StageLink trace={trace} stage={stage.id} animate={animate} />}
              {trace.nodes
                .filter((node) => node.stage === stage.id && node.connection !== 'crew')
                .map((node) => (
                  <button
                    key={node.id}
                    type="button"
                    className={`rounded-xl border px-3 py-2 text-left ${
                      node.id === selected?.id ? 'border-gold bg-gold/10' : 'border-white/10 bg-black/25'
                    }`}
                    aria-pressed={node.id === selected?.id}
                    onClick={() => setSelectedId(node.id)}
                  >
                    <div className="flex items-baseline justify-between gap-2">
                      <span className="font-display text-[16px] font-semibold">{node.title}</span>
                      <span className="mono text-[11px] uppercase tracking-wider text-cyan">{CHIP[node.connection]}</span>
                    </div>
                    <p className="mt-1 text-[14px] leading-snug text-paper/90">{node.summary}</p>
                    <p className="mono mt-1 text-[12px] text-mute">{node.ts ? clock(node.ts) : 'no timestamp'}</p>
                  </button>
                ))}
            </div>
          ))}
        </div>
        {selected && <Detail node={selected} gaps={trace.gaps} />}
      </div>
    </section>
  );
}

function StageLink({
  trace,
  stage,
  animate,
}: {
  trace: ReturnType<typeof buildDecisionTrace>;
  stage: TraceNode['stage'];
  animate: boolean;
}) {
  const incoming = trace.links.filter((link) => trace.nodes.find((node) => node.id === link.to)?.stage === stage);
  const live = incoming.some((link) => link.sameTimestamp);
  const mayMove = incoming.some((link) => linkMayAnimate(link, trace.sample));
  const label = live
    ? 'Shared timestamp'
    : incoming.some((link) => link.sameRun)
      ? 'Same run only'
      : 'No join';
  return (
    <div className="flex items-center gap-2 text-[12px] text-mute" aria-hidden="true">
      <svg width="72" height="14" viewBox="0 0 72 14">
        <line
          x1="0"
          y1="7"
          x2="62"
          y2="7"
          stroke={live ? '#ffd48a' : '#a89a88'}
          strokeWidth="1.4"
          className={animate && mayMove ? 'flow-dash' : undefined}
        />
        <polygon points="62,3 72,7 62,11" fill={live ? '#ffd48a' : '#a89a88'} />
      </svg>
      <span>{label}</span>
    </div>
  );
}

function Detail({ node, gaps }: { node: TraceNode; gaps: readonly string[] }) {
  return (
    <aside className="glass scroll-y p-4" aria-live="polite">
      <div className="kicker">{CHIP[node.connection]}</div>
      <h3 className="mt-2 font-display text-[26px] font-semibold leading-none">{node.title}</h3>
      <p className="mt-3 text-[16px] leading-snug">{node.summary}</p>
      {node.reason && <p className="mt-3 text-[15px] leading-relaxed text-paper/90">{node.reason}</p>}
      <dl className="mt-4 space-y-2 text-[14px]">
        <div>
          <dt className="text-mute">Timestamp</dt>
          <dd className="mono">{node.ts ?? 'None on this row'}</dd>
        </div>
        <div>
          <dt className="text-mute">Symbol</dt>
          <dd className="mono">{node.symbol ?? 'None'}</dd>
        </div>
        <div>
          <dt className="text-mute">Provenance</dt>
          <dd>{node.provenance}</dd>
        </div>
      </dl>
      <div className="mt-4 border-t border-gold/15 pt-3">
        <div className="text-[12px] uppercase tracking-[0.16em] text-gold">Trace gaps</div>
        <ul className="mt-2 space-y-2 text-[14px] leading-snug text-mute">
          {gaps.map((gap) => (
            <li key={gap}>{gap}</li>
          ))}
        </ul>
      </div>
    </aside>
  );
}
