import type { HiveDesk } from '../types/hive';

interface Line {
  id: string;
  text: string;
  tone: 'calm' | 'caution' | 'alert';
}

export function ledgerLines(desk: HiveDesk): Line[] {
  const lines: Line[] = [];
  for (const vote of desk.snapshot.votes) {
    if (vote.owner === 'grok' || vote.owner === 'kronos' || vote.weight > 0) {
      const stub = vote.owner === 'grok' || vote.owner === 'kronos';
      lines.push({
        id: `vote-${vote.id}`,
        text: `${stub ? 'stub · weight 0 · ' : ''}${vote.voter} · ${vote.owner} · ${vote.reason}`,
        tone: vote.weight === 0 ? 'caution' : 'calm',
      });
    }
  }
  for (const event of desk.snapshot.risk.latest_events) {
    lines.push({
      id: `risk-${event.id}`,
      text: event.reason,
      tone: event.kind === 'daily_loss_halt' ? 'alert' : 'calm',
    });
  }
  return lines;
}

export function NarratorTicker({ lines, demo }: { lines: readonly Line[]; demo: boolean }) {
  if (lines.length === 0) return null;
  const loop = [...lines, ...lines];
  return (
    <div className="ticker" aria-label="Ledger tape">
      <div className="ticker-kicker">{demo ? 'LEDGER · DEMO DATA' : 'LEDGER TAPE'}</div>
      <div className="ticker-window">
        <div className="ticker-track">
          {loop.map((line, index) => (
            <span key={`${line.id}-${index}`} className="text-[13px] text-paper/85">
              <i
                className="mr-2 inline-block h-1.5 w-1.5 rounded-full"
                style={{ background: line.tone === 'caution' ? '#e7b15a' : line.tone === 'alert' ? '#e07a86' : '#8fd8e6' }}
              />
              {line.text}
            </span>
          ))}
        </div>
      </div>
    </div>
  );
}
