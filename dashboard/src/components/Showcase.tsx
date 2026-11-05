import { useEffect, useState } from 'react';
import { AnimatePresence, motion } from 'framer-motion';
import type { OwnerCell } from '../adapter/owners';
import type { HiveDesk } from '../types/hive';
import { HiveStage } from './HiveStage';
import { ConsensusGauge } from './ConsensusGauge';
import { RiskShield } from './RiskShield';
import { EquityChart } from './EquityChart';
import { IndicatorBoard } from './IndicatorBoard';
import { PriceChart } from './PriceChart';
import { Ledger, PositionsPanel, TradeTape } from './BookPanels';
import { DecisionFlow } from './DecisionFlow';

const SLIDES = [
  { id: 'hive', title: 'The hive' },
  { id: 'flow', title: 'Decision map' },
  { id: 'markets', title: 'Markets' },
  { id: 'equity', title: 'Equity vs hold' },
  { id: 'prints', title: 'Latest prints' },
  { id: 'book', title: 'Paper book' },
  { id: 'ledger', title: 'Run registry' },
] as const;

const DWELL_MS = 8000;

interface Props {
  desk: HiveDesk;
  cells: readonly OwnerCell[];
  activeOwner: string;
  onSelect: (owner: string) => void;
  initialSlide: string | null;
  demo: boolean;
  onExit: () => void;
}

export function Showcase({ desk, cells, activeOwner, onSelect, initialSlide, demo, onExit }: Props) {
  const lockedIndex = SLIDES.findIndex((slide) => slide.id === initialSlide);
  const locked = lockedIndex >= 0;
  const [index, setIndex] = useState(locked ? lockedIndex : 0);
  const [paused, setPaused] = useState(false);
  const slide = SLIDES[index];
  const cell = cells.find((item) => item.owner === activeOwner);
  const { snapshot } = desk;

  useEffect(() => {
    if (locked || paused) return;
    const timer = window.setTimeout(() => setIndex((current) => (current + 1) % SLIDES.length), DWELL_MS);
    return () => window.clearTimeout(timer);
  }, [index, locked, paused]);

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (event.key === 'Escape') onExit();
      if (event.key === 'ArrowRight') setIndex((current) => (current + 1) % SLIDES.length);
      if (event.key === 'ArrowLeft') setIndex((current) => (current - 1 + SLIDES.length) % SLIDES.length);
      if (event.key === ' ') {
        event.preventDefault();
        setPaused((current) => !current);
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [onExit]);

  return (
    <div className="showcase" data-screen="showcase">
      <div className="relative min-h-0">
        <AnimatePresence mode="wait">
          <motion.div
            key={slide.id}
            className="absolute inset-0"
            initial={{ opacity: 0, y: 14 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
            transition={{ duration: 0.45, ease: 'easeOut' }}
          >
            {slide.id === 'hive' && (
              <div className="grid h-full min-h-0 grid-rows-[minmax(0,1fr)_auto] gap-3">
                <HiveStage cells={cells} consensus={snapshot.consensus} activeOwner={activeOwner} onSelect={onSelect} />
                <div className="grid max-h-[300px] gap-3 md:grid-cols-2">
                  <div className="min-h-0 overflow-auto">
                    <ConsensusGauge consensus={snapshot.consensus} cell={cell} />
                  </div>
                  <RiskShield risk={snapshot.risk} exposure={snapshot.run?.metrics?.exposure ?? null} />
                </div>
              </div>
            )}
            {slide.id === 'flow' && (
              <DecisionFlow desk={desk} sampleFeed={demo || snapshot.meta.mode === 'demo'} />
            )}
            {slide.id === 'markets' && <PriceChart charts={desk.candles} />}
            {slide.id === 'equity' && (
              <EquityChart
                equity={snapshot.equity}
                run={snapshot.run}
                benchmark={desk.benchmark.benchmark}
                demo={demo}
                tall
              />
            )}
            {slide.id === 'prints' && (
              <div className="grid h-full min-h-0 gap-3 lg:grid-cols-[minmax(0,1fr)_320px]">
                <IndicatorBoard rows={snapshot.indicators} symbol={snapshot.run?.symbol ?? ''} />
                <PositionsPanel positions={snapshot.open_positions} />
              </div>
            )}
            {slide.id === 'book' && (
              <div className="grid h-full min-h-0 gap-3 md:grid-cols-2">
                <TradeTape trades={snapshot.trades} orders={desk.orders} />
                <PositionsPanel positions={snapshot.open_positions} />
              </div>
            )}
            {slide.id === 'ledger' && <Ledger runs={desk.runs} activeRunId={snapshot.run?.id ?? null} />}
          </motion.div>
        </AnimatePresence>
      </div>
      <footer className="showcase-bar">
        <div className="hidden font-display text-[11px] tracking-[0.2em] text-gold-bright sm:block">SHOWCASE</div>
        <div className="flex min-w-0 flex-1 items-center gap-1.5">
          {SLIDES.map((item, itemIndex) => (
            <button
              key={item.id}
              type="button"
              className={`seg ${itemIndex === index && !locked && !paused ? 'seg-on' : ''}`}
              onClick={() => setIndex(itemIndex)}
              aria-label={item.title}
            >
              <span
                className="seg-fill"
                style={{ animationDuration: `${DWELL_MS}ms`, width: itemIndex < index || locked ? '100%' : undefined }}
              />
            </button>
          ))}
        </div>
        <div className="mono text-[11px] text-mute">{slide.title}</div>
        <button type="button" className="btn" onClick={() => setPaused((current) => !current)} disabled={locked}>
          {paused ? 'Play' : 'Pause'}
        </button>
        <button type="button" className="btn" onClick={onExit}>Exit</button>
      </footer>
    </div>
  );
}
