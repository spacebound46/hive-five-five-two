import type { OwnerCell } from '../adapter/owners';
import type { Consensus } from '../types/hive';

interface Props {
  consensus: Consensus | null;
  cell: OwnerCell | undefined;
}

function polar(cx: number, cy: number, radius: number, angle: number): [number, number] {
  return [cx + radius * Math.cos(angle), cy + radius * Math.sin(angle)];
}

function arc(cx: number, cy: number, radius: number, start: number, end: number): string {
  const [x1, y1] = polar(cx, cy, radius, start);
  const [x2, y2] = polar(cx, cy, radius, end);
  const large = end - start > Math.PI ? 1 : 0;
  return `M ${x1} ${y1} A ${radius} ${radius} 0 ${large} 1 ${x2} ${y2}`;
}

export function ConsensusGauge({ consensus, cell }: Props) {
  const agreement = consensus?.agreement ?? 0;
  const threshold = consensus?.threshold ?? 0.6;
  const cx = 130;
  const cy = 112;
  const radius = 78;
  const start = (150 * Math.PI) / 180;
  const sweep = (240 * Math.PI) / 180;
  const valueEnd = start + sweep * Math.max(0, Math.min(1, agreement));
  const tick = start + sweep * threshold;
  const [tx1, ty1] = polar(cx, cy, radius - 9, tick);
  const [tx2, ty2] = polar(cx, cy, radius + 10, tick);
  const passing = consensus?.direction === 'long';
  const tone = passing ? '#ffd48a' : '#e7b15a';
  const shown = consensus ? (agreement * 100).toFixed(1) : '—';

  return (
    <section className="glass flex flex-col px-3 pb-3 pt-3">
      <div className="flex items-center justify-between">
        <h2 className="kicker">Consensus</h2>
        <span className="mono text-[10px] text-mute">long share · weight × strength</span>
      </div>
      <svg viewBox="0 0 260 168" className="mx-auto mt-1 w-full max-w-[280px]" role="img" aria-label={`Agreement ${shown} percent`}>
        <path d={arc(cx, cy, radius, start, start + sweep)} fill="none" stroke="rgba(243,236,223,0.1)" strokeWidth="10" strokeLinecap="round" />
        {consensus && agreement > 0.01 && (
          <path d={arc(cx, cy, radius, start, valueEnd)} fill="none" stroke={tone} strokeWidth="10" strokeLinecap="round" />
        )}
        <line x1={tx1} y1={ty1} x2={tx2} y2={ty2} stroke="#8fd8e6" strokeWidth="2" />
        <text x={cx} y={cy - 4} textAnchor="middle" fill="#f3ecdf" fontFamily="JetBrains Mono, monospace" fontSize="28">
          {shown}
        </text>
        <text x={cx} y={cy + 16} textAnchor="middle" fill={tone} fontFamily="Syne, sans-serif" fontSize="12" letterSpacing="2">
          {(consensus?.direction ?? 'none').toUpperCase()}
        </text>
        <text x="28" y="158" fill="#a89a88" fontFamily="JetBrains Mono, monospace" fontSize="9">0</text>
        <text x="176" y="158" fill="#8fd8e6" fontFamily="JetBrains Mono, monospace" fontSize="9">
          {Math.round(threshold * 100)}% GATE
        </text>
      </svg>
      <p className="text-center text-[12px] text-mute">
        {passing
          ? `Long share clears the ${Math.round(threshold * 100)}% gate. Risk can still say no.`
          : consensus
            ? `Long share is under the ${Math.round(threshold * 100)}% gate.`
            : 'No consensus row on this run.'}
      </p>
      {cell && (
        <div className="mt-3 border-t border-gold/10 pt-3">
          <div className="flex items-baseline justify-between gap-2">
            <div>
              <div className="font-display text-[15px] font-semibold">{cell.name}</div>
              <div className="text-[11px] uppercase tracking-[0.16em] text-mute">{cell.role}</div>
            </div>
            <div className="mono text-right text-[11px] text-gold">
              {cell.crew
                ? 'CREW · NOT A VOTE'
                : cell.owner === 'kronos' || cell.owner === 'grok'
                  ? 'STUB · WEIGHT 0 · NOT CONNECTED'
                  : cell.probation
                    ? 'WEIGHT 0 · OUT OF THE GATE'
                    : `weight ${cell.weight.toFixed(2)}`}
            </div>
          </div>
          <p className="mt-2 text-[13px] leading-snug text-paper/90">{cell.reason}</p>
          <ul className="mt-2 space-y-1">
            {cell.votes.map((vote) => (
              <li key={vote.id} className="flex items-baseline justify-between gap-2 text-[11px] text-mute">
                <span>{vote.voter}</span>
                <span className="mono text-paper/80">
                  {vote.direction} · w {vote.weight.toFixed(1)} · {vote.participates ? 'in' : 'out'}
                </span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}
