import { useEffect, useRef, useState, type RefObject } from 'react';
import type { OwnerCell } from '../adapter/owners';
import type { Consensus } from '../types/hive';

interface Props {
  cells: readonly OwnerCell[];
  consensus: Consensus | null;
  activeOwner: string;
  onSelect: (owner: string) => void;
}

function useSize(ref: RefObject<HTMLDivElement | null>) {
  const [size, setSize] = useState({ width: 0, height: 0 });
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const apply = () => setSize({ width: el.clientWidth, height: el.clientHeight });
    apply();
    const observer = new ResizeObserver(apply);
    observer.observe(el);
    return () => observer.disconnect();
  }, [ref]);
  return size;
}

function hexPoints(cx: number, cy: number, radius: number): string {
  return Array.from({ length: 6 }, (_, i) => {
    const angle = -Math.PI / 2 + (i * Math.PI) / 3;
    return `${cx + radius * Math.cos(angle)},${cy + radius * Math.sin(angle)}`;
  }).join(' ');
}

function layout(width: number, height: number, count: number) {
  const pad = 12;
  const availW = Math.max(120, width - pad * 2);
  const availH = Math.max(120, height - pad * 2);
  let rx = availW / 2;
  let ry = availH / 2;
  let cellR = 40;
  for (let pass = 0; pass < 5; pass += 1) {
    let minChord = Infinity;
    for (let i = 0; i < count; i += 1) {
      const a1 = -Math.PI / 2 + (i * 2 * Math.PI) / count;
      const a2 = a1 + (2 * Math.PI) / count;
      const dx = rx * (Math.cos(a2) - Math.cos(a1));
      const dy = ry * (Math.sin(a2) - Math.sin(a1));
      minChord = Math.min(minChord, Math.hypot(dx, dy));
    }
    cellR = Math.min(minChord * 0.36, 92);
    if (Math.min(rx, ry) < cellR * 2.5) cellR = Math.min(rx, ry) / 2.6;
    const scale = Math.min((availW / 2) / (rx + cellR), (availH / 2) / (ry + cellR));
    if (scale < 0.999) {
      rx *= scale;
      ry *= scale;
    }
  }
  const coreR = Math.max(36, Math.min(cellR * 1.02, Math.min(rx, ry) - cellR - 12));
  return { rx, ry, cellR: Math.max(32, cellR), coreR };
}

function voteColor(direction: string, probation: boolean): string {
  if (probation) return '#e7b15a';
  if (direction === 'long') return '#7dcea0';
  if (direction === 'short') return '#e07a86';
  return '#c4b8a8';
}

export function HiveStage({ cells, consensus, activeOwner, onSelect }: Props) {
  const frame = useRef<HTMLDivElement>(null);
  const { width, height } = useSize(frame);
  const [pulsing, setPulsing] = useState(activeOwner);
  const voters = cells.filter((cell) => !cell.crew);
  const crew = cells.filter((cell) => cell.crew);
  const centerX = width / 2;
  const centerY = height / 2;
  const ring = width > 0 && height > 0 && voters.length > 0 ? layout(width, height, voters.length) : null;
  const reduce = typeof window !== 'undefined' && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const agreement = consensus ? Math.round(consensus.agreement * 1000) / 10 : null;

  useEffect(() => {
    if (reduce || cells.length === 0) return;
    const ringOwners = cells.filter((cell) => !cell.crew);
    let index = Math.max(0, ringOwners.findIndex((cell) => cell.owner === activeOwner));
    const timer = window.setInterval(() => {
      index = (index + 1) % ringOwners.length;
      setPulsing(ringOwners[index].owner);
    }, 3200);
    return () => window.clearInterval(timer);
  }, [cells, activeOwner, reduce]);

  return (
    <section className="hive-stage" aria-label="Hive of ledger voters">
      <header className="flex items-start justify-between gap-3 px-4 pb-1 pt-3">
        <div>
          <div className="kicker">The hive</div>
          <p className="mt-1 max-w-md text-[12px] leading-snug text-mute">
            Dashed cells are weight zero. Kronos and Grok are stubs, not live connections. Vibe and Rooster (Jarvis) are crew: they sit outside and do not vote.
          </p>
        </div>
        <div className="mono text-right text-[10px] uppercase tracking-[0.16em] text-mute">
          <div>{voters.length} voters · {crew.length} crew</div>
          <div className="text-gold-bright">{consensus ? `${Math.round(consensus.threshold * 100)}% gate` : 'no print'}</div>
        </div>
      </header>
      <div ref={frame} className="relative min-h-0 flex-1">
        {ring && (
          <svg width={width} height={height} role="group" className="absolute inset-0">
            <defs>
              <radialGradient id="coreGlow" cx="50%" cy="45%" r="65%">
                <stop offset="0%" stopColor="rgba(255,212,138,0.38)" />
                <stop offset="55%" stopColor="rgba(231,177,90,0.1)" />
                <stop offset="100%" stopColor="rgba(0,0,0,0)" />
              </radialGradient>
              <filter id="soft" x="-40%" y="-40%" width="180%" height="180%">
                <feGaussianBlur stdDeviation="5" />
              </filter>
            </defs>
            {voters.map((cell, index) => {
              const angle = -Math.PI / 2 + (index * 2 * Math.PI) / voters.length;
              const x = centerX + ring.rx * Math.cos(angle);
              const y = centerY + ring.ry * Math.sin(angle);
              const vx = x - centerX;
              const vy = y - centerY;
              const len = Math.hypot(vx, vy) || 1;
              const path = curve(x, y, centerX, centerY, vx / len, vy / len, ring.cellR, ring.coreR);
              return (
                <g key={`path-${cell.owner}`}>
                  <path
                    d={path}
                    fill="none"
                    stroke={cell.probation ? 'rgba(231,177,90,0.35)' : 'rgba(255,212,138,0.55)'}
                    strokeWidth={cell.owner === activeOwner ? 1.8 : 1.15}
                    className={reduce ? undefined : 'hive-flow'}
                    style={{ animationDelay: `${index * 0.18}s` }}
                  />
                  {!reduce && !cell.probation && (
                    <circle r="2.15" fill="#ffe3ad">
                      <animateMotion dur={`${2.6 + index * 0.18}s`} repeatCount="indefinite" path={path} />
                    </circle>
                  )}
                </g>
              );
            })}
            <g>
              <polygon points={hexPoints(centerX, centerY, ring.coreR * 1.22)} className="core-ring" />
              <polygon points={hexPoints(centerX, centerY, ring.coreR)} fill="url(#coreGlow)" stroke="#ffd48a" strokeWidth="1.6" />
              <text x={centerX} y={centerY - ring.coreR * 0.22} textAnchor="middle" fill="#a89a88" fontFamily="Syne, sans-serif" fontSize={Math.max(9, ring.coreR * 0.15)} letterSpacing="2">
                {(consensus?.direction ?? 'flat').toUpperCase()}
              </text>
              <text x={centerX} y={centerY + ring.coreR * 0.2} textAnchor="middle" fill="#ffd48a" fontFamily="JetBrains Mono, monospace" fontSize={Math.max(16, ring.coreR * 0.34)}>
                {agreement == null ? '—' : `${agreement}%`}
              </text>
              <text x={centerX} y={centerY + ring.coreR * 0.46} textAnchor="middle" fill="#a89a88" fontFamily="Outfit, sans-serif" fontSize={Math.max(8, ring.coreR * 0.12)}>
                {consensus && consensus.direction === 'long' ? 'clears gate' : 'below gate'}
              </text>
            </g>
            {voters.map((cell, index) => {
              const angle = -Math.PI / 2 + (index * 2 * Math.PI) / voters.length;
              const x = centerX + ring.rx * Math.cos(angle);
              const y = centerY + ring.ry * Math.sin(angle);
              const stub = cell.owner === 'kronos' || cell.owner === 'grok';
              const color = voteColor(cell.direction, cell.probation || stub);
              const active = cell.owner === activeOwner;
              const live = cell.owner === pulsing || active;
              const nameSize = Math.max(12, ring.cellR * 0.22);
              const small = Math.max(8, ring.cellR * 0.125);
              return (
                <g
                  key={cell.owner}
                  role="button"
                  tabIndex={0}
                  className={live && !reduce ? 'cell-live' : undefined}
                  style={{ cursor: 'pointer' }}
                  aria-pressed={active}
                  aria-label={stub ? `${cell.name}, stub, weight 0, not a live connection` : `${cell.name}, ${cell.role}, ${cell.probation ? 'weight zero' : cell.direction}, weight ${cell.weight}`}
                  onMouseEnter={() => onSelect(cell.owner)}
                  onFocus={() => onSelect(cell.owner)}
                  onClick={() => onSelect(cell.owner)}
                  onKeyDown={(event) => {
                    if (event.key === 'Enter' || event.key === ' ') {
                      event.preventDefault();
                      onSelect(cell.owner);
                    }
                  }}
                >
                  <polygon points={hexPoints(x, y, ring.cellR + 5)} fill={color} opacity={active ? 0.18 : 0.07} filter="url(#soft)" />
                  <polygon
                    points={hexPoints(x, y, ring.cellR)}
                    fill={cell.probation ? 'rgba(231,177,90,0.05)' : 'rgba(125,206,160,0.06)'}
                    stroke={color}
                    strokeWidth={active ? 2.2 : 1.35}
                    strokeDasharray={cell.probation ? '4 3' : undefined}
                  />
                  <text x={x} y={y - ring.cellR * 0.28} textAnchor="middle" fill="#f3ecdf" fontFamily="Syne, sans-serif" fontSize={nameSize} fontWeight={700}>
                    {cell.name}
                  </text>
                  <text x={x} y={y - ring.cellR * 0.06} textAnchor="middle" fill="#a89a88" fontFamily="Outfit, sans-serif" fontSize={small} letterSpacing="1.4">
                    {cell.title.toUpperCase()}
                  </text>
                  <text x={x} y={y + ring.cellR * 0.18} textAnchor="middle" fill={color} fontFamily="JetBrains Mono, monospace" fontSize={small + 1}>
                    {stub ? 'STUB · W 0' : cell.probation ? 'WEIGHT 0' : `${cell.direction.toUpperCase()} · ${cell.weight.toFixed(0)}`}
                  </text>
                  <text x={x} y={y + ring.cellR * 0.42} textAnchor="middle" fill={cell.probation || stub ? '#e7b15a' : '#a89a88'} fontFamily="JetBrains Mono, monospace" fontSize={small}>
                    {stub ? 'NOT LIVE' : cell.probation ? 'WEIGHT 0' : `${cell.votes.length} signal${cell.votes.length === 1 ? '' : 's'}`}
                  </text>
                </g>
              );
            })}
            {crew.map((cell, index) => {
              const radius = Math.max(30, Math.min(46, ring.cellR * 0.62));
              const x = index === 0 ? radius + 16 : width - radius - 16;
              const y = radius + 6;
              const active = cell.owner === activeOwner;
              return (
                <g
                  key={cell.owner}
                  role="button"
                  tabIndex={0}
                  style={{ cursor: 'pointer' }}
                  aria-pressed={active}
                  aria-label={`${cell.name}, crew, not a voter`}
                  onMouseEnter={() => onSelect(cell.owner)}
                  onFocus={() => onSelect(cell.owner)}
                  onClick={() => onSelect(cell.owner)}
                  onKeyDown={(event) => {
                    if (event.key === 'Enter' || event.key === ' ') {
                      event.preventDefault();
                      onSelect(cell.owner);
                    }
                  }}
                >
                  <polygon
                    points={hexPoints(x, y, radius)}
                    fill="rgba(143,216,230,0.06)"
                    stroke="#8fd8e6"
                    strokeWidth={active ? 2 : 1.25}
                    strokeDasharray="2 3"
                  />
                  <text x={x} y={y - radius * 0.22} textAnchor="middle" fill="#f3ecdf" fontFamily="Syne, sans-serif" fontSize={Math.max(11, radius * 0.28)} fontWeight={700}>
                    {cell.name}
                  </text>
                  <text x={x} y={y + radius * 0.08} textAnchor="middle" fill="#8fd8e6" fontFamily="Outfit, sans-serif" fontSize={Math.max(8, radius * 0.16)} letterSpacing="1.2">
                    {cell.title.toUpperCase()}
                  </text>
                  <text x={x} y={y + radius * 0.38} textAnchor="middle" fill="#8fd8e6" fontFamily="JetBrains Mono, monospace" fontSize={Math.max(8, radius * 0.16)}>
                    CREW
                  </text>
                </g>
              );
            })}
          </svg>
        )}
      </div>
    </section>
  );
}

function curve(x: number, y: number, cx: number, cy: number, ux: number, uy: number, cellR: number, coreR: number): string {
  const x1 = x - ux * (cellR + 6);
  const y1 = y - uy * (cellR + 6);
  const x2 = cx + ux * (coreR + 10);
  const y2 = cy + uy * (coreR + 10);
  const mx = (x1 + x2) / 2 + uy * 16;
  const my = (y1 + y2) / 2 - ux * 16;
  return `M ${x1} ${y1} Q ${mx} ${my} ${x2} ${y2}`;
}
