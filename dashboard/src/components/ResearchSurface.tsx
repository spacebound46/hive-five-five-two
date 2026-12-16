import { pct, usd } from '../adapter/format';
import { RESEARCH_FOOTER, buildResearch, type ChangeRow, type ResearchView } from '../adapter/research';
import type { HiveDesk } from '../types/hive';

export function ResearchFooter() {
  return (
    <footer className="research-footer" data-section="footer">
      {RESEARCH_FOOTER}
    </footer>
  );
}

export function ResearchSurface({ desk, illustrative }: { desk: HiveDesk; illustrative: boolean }) {
  const view = buildResearch(desk, illustrative);
  return (
    <section className="research-band" aria-label="Research workflow">
      <PortfolioSection view={view} />
      <UniverseSection view={view} />
      <RelationshipsSection view={view} />
      <AgentSection view={view} />
      <AuditSection view={view} />
      <ArchitectureSection />
      <MethodologySection view={view} />
    </section>
  );
}

function PortfolioSection({ view }: { view: ResearchView }) {
  const book = view.portfolio;
  return (
    <section className="glass px-4 py-3" data-section="portfolio">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="kicker">Portfolio and risk</h2>
        {book.sparse && <span className="badge badge-halt">SPARSE SAMPLE</span>}
      </div>
      <p className="mt-1 text-[12px] text-mute">
        {view.illustrative ? 'Illustrative demo book. ' : 'Paper book. '}
        {book.trades} closed trade{book.trades === 1 ? '' : 's'} behind these figures.
        {book.sparse ? ` Fewer than 30 trades is a sparse sample.` : ''}
      </p>
      <div className="mt-3 grid gap-2 sm:grid-cols-2 lg:grid-cols-4">
        <Stat label="Illustrative equity" value={book.equity == null ? '—' : usd(book.equity, 0)} />
        <Stat label="Cash" value={book.cash == null ? 'missing input' : usd(book.cash, 0)} />
        <Stat label="Modeled fees" value={usd(book.fees, 2)} />
        <Stat label="Cost mode" value={book.costMode ?? 'missing input'} />
        <Stat label="Portfolio heat" value={book.heat == null ? 'missing input' : pct(book.heat, 1)} />
        <Stat label="Gross exposure" value={book.gross == null ? 'missing input' : pct(book.gross, 1)} />
        <Stat label="Net exposure" value={book.net == null ? 'missing input' : pct(book.net, 1)} />
        <Stat label="Vol-scaled gross" value={book.volScaledGross == null ? 'missing input' : pct(book.volScaledGross, 1)} />
        <Stat label="Vol-scaled net" value={book.volScaledNet == null ? 'missing input' : pct(book.volScaledNet, 1)} />
        <Stat label="Drawdown" value={book.drawdown == null ? '—' : pct(book.drawdown, 1)} />
        <Stat label="Daily halt" value={book.dailyHalt ? 'TRIPPED' : 'OFF'} />
        <Stat label="Halt limit" value={pct(-Math.abs(book.haltLimit), 1)} />
      </div>
      <p className="mt-2 text-[12px] leading-snug text-mute">{book.cashNote} {book.heatNote} {book.exposureNote}</p>
    </section>
  );
}

function UniverseSection({ view }: { view: ResearchView }) {
  return (
    <section className="glass px-4 py-3" data-section="universe">
      <h2 className="kicker">Research universe</h2>
      <p className="mt-1 text-[12px] text-mute">
        Technology ETFs and BTC-USD, ETH-USD, SOL-USD. A blank cell is a missing input, not a flat signal.
      </p>
      <div className="scroll-y mt-2">
        <table className="research-table">
          <thead>
            <tr>
              <th>Symbol</th>
              <th>Regime</th>
              <th>Signal</th>
              <th>Volatility</th>
              <th>Scaled exposure</th>
              <th>Data quality</th>
              <th>Since prior run</th>
            </tr>
          </thead>
          <tbody>
            {view.universe.map((row) => (
              <tr key={row.label} data-artifact={row.artifact ? 'yes' : 'no'}>
                <td>{row.label}</td>
                <td>{row.regime ?? '—'}</td>
                <td>{row.signal ?? '—'}</td>
                <td>{row.volatility == null ? '—' : pct(row.volatility, 1)}</td>
                <td>{row.scaledExposure == null ? '—' : pct(row.scaledExposure, 1)}</td>
                <td>{row.dataQuality}</td>
                <td>{row.sincePrior}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}

function RelationshipsSection({ view }: { view: ResearchView }) {
  return (
    <section className="glass px-4 py-3" data-section="relationships">
      <h2 className="kicker">Relationships and changes</h2>
      <p className="mt-1 text-[12px] text-mute">
        Correlation window {view.correlation.observations} overlapping return bars
        {view.correlation.asOf ? ` ending ${view.correlation.asOf} UTC` : ''}.
        {' '}{view.correlation.note}
        {view.priorRunId ? ` Changes compare with run ${view.priorRunId}.` : ''}
      </p>
      <div className="mt-2 grid gap-3 lg:grid-cols-2">
        <table className="research-table">
          <thead>
            <tr>
              <th>Pair</th>
              <th>Correlation</th>
              <th>Bars</th>
            </tr>
          </thead>
          <tbody>
            {view.correlation.pairs.map((pair) => (
              <tr key={`${pair.left}-${pair.right}`}>
                <td>{pair.left} / {pair.right}</td>
                <td>{pair.value == null ? 'insufficient window' : pair.value.toFixed(2)}</td>
                <td>{pair.observations}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <table className="research-table">
          <thead>
            <tr>
              <th>Field</th>
              <th>Status</th>
              <th>Detail</th>
            </tr>
          </thead>
          <tbody>
            {view.changes.map((row) => (
              <tr key={row.field}>
                <td>{row.field}</td>
                <td><ChangeMark row={row} /></td>
                <td>{row.detail}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}

function ChangeMark({ row }: { row: ChangeRow }) {
  const className = row.status === 'changed' ? 'badge-oos' : row.status === 'missing-input' ? 'badge-halt' : 'badge-done';
  return <span className={`badge ${className}`}>{row.status}</span>;
}

function AgentSection({ view }: { view: ResearchView }) {
  return (
    <section className="glass px-4 py-3" data-section="agent-room">
      <h2 className="kicker">Agent room</h2>
      <p className="mt-1 text-[12px] text-mute">Simulated research roles. None of them placed a trade.</p>
      <div className="mt-2 grid gap-2 md:grid-cols-2 xl:grid-cols-3">
        {view.agents.map((agent) => (
          <article key={agent.role} className="rounded-2xl border border-white/10 bg-black/20 px-3 py-2">
            <div className="flex items-baseline justify-between gap-2">
              <h3 className="font-display text-[15px] font-semibold">{agent.role}</h3>
              <span className="mono text-[10px] uppercase text-gold">{agent.status}</span>
            </div>
            <p className="mt-1 text-[12px] text-paper/90">{agent.output}</p>
            <p className="mt-1 text-[11px] text-mute">
              Handoff {agent.handoff}. Run {agent.runId ?? '—'}. {agent.skillVersion}
            </p>
          </article>
        ))}
      </div>
    </section>
  );
}

function AuditSection({ view }: { view: ResearchView }) {
  return (
    <section className="glass px-4 py-3" data-section="audit">
      <h2 className="kicker">Audit trail</h2>
      <p className="mt-1 text-[12px] text-mute">Chronological ledger events. Identifiers only. No credentials.</p>
      <div className="scroll-y mt-2 max-h-64">
        <ol className="space-y-1">
          {view.audit.map((event) => (
            <li key={event.id} className="grid grid-cols-[148px_110px_1fr] gap-2 border-b border-gold/10 py-1 text-[12px]">
              <span className="mono text-mute">{event.ts.slice(0, 16).replace('T', ' ')}</span>
              <span className="text-gold/90">{event.kind}</span>
              <span>{event.detail}</span>
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}

function ArchitectureSection() {
  return (
    <section className="glass px-4 py-3" data-section="architecture">
      <h2 className="kicker">Architecture lab</h2>
      <div className="mt-2 grid gap-2 md:grid-cols-2">
        <article className="rounded-2xl border border-white/10 bg-black/20 px-3 py-2">
          <h3 className="font-display text-[15px] font-semibold">Skill / rubric refinement</h3>
          <p className="mt-1 text-[13px] leading-snug text-paper/90">Improves instructions and evaluation traces.</p>
        </article>
        <article className="rounded-2xl border border-white/10 bg-black/20 px-3 py-2">
          <h3 className="font-display text-[15px] font-semibold">Pipeline orchestration</h3>
          <p className="mt-1 text-[13px] leading-snug text-paper/90">Sequences ingest, validation, calculation, and ledger stages.</p>
        </article>
      </div>
      <p className="mt-2 text-[12px] text-mute">
        These are complementary and not interchangeable. Neither may bypass the paper-only gate.
      </p>
    </section>
  );
}

function MethodologySection({ view }: { view: ResearchView }) {
  return (
    <section className="glass px-4 py-3" data-section="methodology">
      <h2 className="kicker">Methodology</h2>
      <dl className="mt-2 grid gap-2 md:grid-cols-2">
        {view.methodology.map((item) => (
          <div key={item.label}>
            <dt className="text-[11px] uppercase tracking-[0.14em] text-gold/80">{item.label}</dt>
            <dd className="text-[13px] leading-snug text-paper/90">{item.value}</dd>
          </div>
        ))}
      </dl>
    </section>
  );
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-xl border border-white/5 bg-black/20 px-2.5 py-2">
      <div className="text-[10px] uppercase tracking-[0.14em] text-mute">{label}</div>
      <div className="mono mt-1 text-[13px] text-paper">{value}</div>
    </div>
  );
}
