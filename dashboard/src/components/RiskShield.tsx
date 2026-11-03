import { pct } from '../adapter/format';
import type { RiskState } from '../types/hive';

export function RiskShield({ risk, exposure }: { risk: RiskState; exposure: number | null }) {
  const halted = risk.killswitch || risk.daily_loss_halt;
  const color = halted ? '#e07a86' : '#7dcea0';
  const glow = halted ? 'rgba(224,122,134,0.5)' : 'rgba(125,206,160,0.45)';
  const title = risk.killswitch ? 'KILLSWITCH' : risk.daily_loss_halt ? 'DAILY HALT' : 'SHIELD CLEAR';
  const detail = risk.killswitch
    ? 'Killswitch is on. New paper entries wait for hive unkill.'
    : risk.daily_loss_halt
      ? 'The latest risk event is a daily-loss halt.'
      : 'Killswitch off. Daily-loss halt off. Risk can still veto a later bar.';

  return (
    <section className="glass flex h-full min-h-0 flex-col px-3 py-3" aria-label="Risk shield">
      <div className="flex items-center justify-between">
        <h2 className="kicker">Risk shield</h2>
        <span className="mono text-[10px] text-mute">read only</span>
      </div>
      <div className="mt-3 flex items-center gap-3">
        <svg width="54" height="62" viewBox="0 0 54 62" aria-hidden="true" style={{ filter: `drop-shadow(0 0 10px ${glow})` }}>
          <path d="M27 2 L50 12 V30 C50 44 39 54 27 60 C15 54 4 44 4 30 V12 Z" fill="rgba(0,0,0,0.35)" stroke={color} strokeWidth="1.6" />
          <path d="M27 10 L42 16.5 V30 C42 40 35 47.5 27 52 C19 47.5 12 40 12 30 V16.5 Z" fill={color} opacity="0.16" />
        </svg>
        <div>
          <div className="font-display text-[22px] font-bold leading-none tracking-[0.08em]" style={{ color }}>
            {title}
          </div>
          <p className="mt-1 text-[12px] leading-snug text-mute">{detail}</p>
        </div>
      </div>
      <div className="mt-4 space-y-2">
        <Flag on={risk.killswitch} label="Killswitch" value={risk.killswitch ? 'ARMED' : 'OFF'} />
        <Flag on={risk.daily_loss_halt} label="Daily-loss halt" value={risk.daily_loss_halt ? 'TRIPPED' : 'OFF'} />
      </div>
      <div className="mt-4 flex items-center justify-between text-[11px] text-mute">
        <span>Halt limit</span>
        <span className="mono text-rose">{pct(-Math.abs(risk.halt_limit), 1)}</span>
      </div>
      <div className="mt-2 flex items-center justify-between text-[11px] text-mute">
        <span>Exposure</span>
        <span className="mono text-cyan">{exposure == null ? '—' : pct(exposure, 1)}</span>
      </div>
      {risk.latest_events[0] && (
        <p className="mt-3 text-[12px] leading-snug text-mute">
          <span className="text-gold/80">{risk.latest_events[0].kind}</span> · {risk.latest_events[0].reason}
        </p>
      )}
    </section>
  );
}

function Flag({ on, label, value }: { on: boolean; label: string; value: string }) {
  return (
    <div className="flex items-center justify-between rounded-xl border border-white/5 bg-black/20 px-2.5 py-1.5">
      <span className="flex items-center gap-2 text-[12px] text-paper/90">
        <i className="lamp" style={{ color: on ? '#e07a86' : '#7dcea0', background: on ? '#e07a86' : '#7dcea0' }} />
        {label}
      </span>
      <span className="mono text-[11px]" style={{ color: on ? '#e07a86' : '#7dcea0' }}>{value}</span>
    </div>
  );
}
