import type { HiveDesk, Order, RiskEvent, Vote } from '../types/hive';

export type TraceConnection = 'deterministic' | 'stub' | 'weight-zero' | 'crew' | 'ledger' | 'missing';

export interface TraceNode {
  id: string;
  stage: 'signals' | 'consensus' | 'risk' | 'paper' | 'ledger';
  title: string;
  connection: TraceConnection;
  summary: string;
  reason: string | null;
  ts: string | null;
  symbol: string | null;
  provenance: string;
}

export interface TraceLink {
  id: string;
  from: string;
  to: string;
  /** True only when both ends share a ledger timestamp and symbol. */
  sameTimestamp: boolean;
  /** True when both ends are rows of the same run id. Not a cause. */
  sameRun: boolean;
  label: string;
}

export interface DecisionTrace {
  nodes: TraceNode[];
  links: TraceLink[];
  gaps: string[];
  /** Seeded or engine-demo rows. Motion on this trace is sample motion. */
  sample: boolean;
}

const DETERMINISTIC = new Set(['trend', 'momentum', 'breakout_volume']);
const STUBS = new Set(['kronos', 'grok_sentiment']);

const OWNER_NOTE: Record<string, string> = {
  manus: 'Owner label only. This is the trend rule. No external Manus connection is configured.',
  claude: 'Owner label only. This is the momentum rule. It is not proof a Claude model is connected.',
  copilot: 'Owner label only. This is the breakout-and-volume rule. It is not proof Copilot is connected.',
  cursor: 'Owner label for indicator voters that stay at weight zero until a validated run.',
  grok: 'Stub. Weight zero. Logged, not a live Grok connection.',
  kronos: 'Stub. Weight zero. Not a live Kronos connection.',
};

function sameInstant(a: string | null | undefined, b: string | null | undefined): boolean {
  if (!a || !b) return false;
  const left = Date.parse(a);
  const right = Date.parse(b);
  if (Number.isNaN(left) || Number.isNaN(right)) return a === b;
  return left === right;
}

function voteConnection(vote: Vote): TraceConnection {
  if (STUBS.has(vote.voter) || vote.weight === 0) {
    return STUBS.has(vote.voter) ? 'stub' : 'weight-zero';
  }
  if (DETERMINISTIC.has(vote.voter)) return 'deterministic';
  return 'ledger';
}

function latestOrder(orders: readonly Order[]): Order | null {
  if (orders.length === 0) return null;
  return [...orders].sort((a, b) => (a.ts < b.ts ? 1 : a.ts > b.ts ? -1 : b.id - a.id))[0];
}

function matchingEvent(events: readonly RiskEvent[], ts: string | null, symbol: string | null): RiskEvent | null {
  return (
    events.find((event) => sameInstant(event.ts, ts) && (symbol == null || event.symbol == null || event.symbol === symbol)) ??
    null
  );
}

/** Build a trace from one snapshot. Links are timestamp or run-id matches only. */
export function buildDecisionTrace(desk: HiveDesk, sample: boolean): DecisionTrace {
  const { snapshot, orders } = desk;
  const consensus = snapshot.consensus;
  const run = snapshot.run;
  const nodes: TraceNode[] = [];
  const links: TraceLink[] = [];
  const gaps = [
    'The snapshot publishes the latest vote bar, not a decision history. Older fills are not joined to that bar unless the timestamps match.',
  ];

  for (const vote of snapshot.votes) {
    const connection = voteConnection(vote);
    const excluded = vote.weight === 0 || Number(vote.participates) === 0;
    nodes.push({
      id: `vote-${vote.id}`,
      stage: 'signals',
      title: vote.voter,
      connection,
      summary: `${vote.direction} · weight ${vote.weight} · ${vote.owner}`,
      reason: vote.reason,
      ts: vote.ts,
      symbol: vote.symbol,
      provenance: OWNER_NOTE[vote.owner] ?? 'Ledger vote row.',
    });
    if (!consensus || excluded) continue;
    const matched = sameInstant(vote.ts, consensus.ts) && vote.symbol === consensus.symbol;
    links.push({
      id: `vote-${vote.id}-consensus`,
      from: `vote-${vote.id}`,
      to: 'consensus',
      sameTimestamp: matched,
      sameRun: vote.run_id === consensus.run_id,
      label: matched
        ? 'Same vote bar as the consensus row. Not a model transcript.'
        : 'No shared timestamp with the consensus row.',
    });
  }

  nodes.push(
    {
      id: 'crew-vibe',
      stage: 'signals',
      title: 'Vibe',
      connection: 'crew',
      summary: 'Look · design · not a voter',
      reason: 'Crew. This cell is not in the vote table and does not enter the agreement.',
      ts: null,
      symbol: null,
      provenance: 'Interface crew. No ledger vote.',
    },
    {
      id: 'crew-rooster',
      stage: 'signals',
      title: 'Rooster (Jarvis)',
      connection: 'crew',
      summary: 'Jarvis · chief of staff · not a voter',
      reason: 'Crew. Rooster is Jarvis, the chief of staff. Not in the vote table and does not enter the agreement.',
      ts: null,
      symbol: null,
      provenance: 'Interface crew. No ledger vote.',
    },
  );

  if (consensus) {
    nodes.push({
      id: 'consensus',
      stage: 'consensus',
      title: 'Weighted consensus',
      connection: 'ledger',
      summary: `${consensus.direction} · ${(consensus.agreement * 100).toFixed(1)}% long share · gate ${(consensus.threshold * 100).toFixed(0)}%`,
      reason: 'Agreement is long-side weight times strength over participating weight. Weight-zero rows are omitted.',
      ts: consensus.ts,
      symbol: consensus.symbol,
      provenance: `Consensus row ${consensus.id} on run ${consensus.run_id}.`,
    });
  } else {
    nodes.push({
      id: 'consensus',
      stage: 'consensus',
      title: 'Weighted consensus',
      connection: 'missing',
      summary: 'No consensus row',
      reason: null,
      ts: null,
      symbol: null,
      provenance: 'The ledger has no consensus row for this run.',
    });
    gaps.push('No consensus row, so nothing is joined to the vote bar.');
  }

  const riskEvent = matchingEvent(snapshot.risk.latest_events, consensus?.ts ?? null, consensus?.symbol ?? null);
  nodes.push({
    id: 'risk',
    stage: 'risk',
    title: 'Risk gate',
    connection: 'ledger',
    summary: snapshot.risk.killswitch
      ? 'Killswitch armed'
      : snapshot.risk.daily_loss_halt
        ? 'Daily-loss halt tripped'
        : `Open · halt line ${(snapshot.risk.halt_limit * 100).toFixed(1)}%`,
    reason: snapshot.risk.latest_events[0]?.reason ?? 'No risk event on this run.',
    ts: snapshot.risk.latest_events[0]?.ts ?? null,
    symbol: snapshot.risk.latest_events[0]?.symbol ?? null,
    provenance: riskEvent
      ? 'A risk event shares the consensus timestamp. That is not proof the event caused the vote.'
      : 'Current killswitch and halt flags. They are not joined to the vote bar.',
  });
  links.push({
    id: 'consensus-risk',
    from: 'consensus',
    to: 'risk',
    sameTimestamp: Boolean(riskEvent),
    sameRun: consensus != null && snapshot.risk.latest_events.some((event) => event.run_id === consensus.run_id),
    label: riskEvent
      ? 'Same timestamp as the consensus row. Not a causal proof.'
      : 'No risk event shares the consensus timestamp.',
  });

  const order = latestOrder(orders);
  const orderMatchesConsensus =
    order != null && consensus != null && sameInstant(order.ts, consensus.ts) && order.symbol === consensus.symbol;
  if (order) {
    nodes.push({
      id: 'paper',
      stage: 'paper',
      title: 'Paper order',
      connection: 'ledger',
      summary: `${order.side} ${order.qty} ${order.symbol} · ${order.status}`,
      reason: order.reason,
      ts: order.ts,
      symbol: order.symbol,
      provenance: orderMatchesConsensus
        ? 'This fill shares the consensus timestamp.'
        : 'Latest fill on the loaded run. It does not share the vote bar timestamp.',
    });
  } else {
    nodes.push({
      id: 'paper',
      stage: 'paper',
      title: 'Paper order',
      connection: 'missing',
      summary: 'No paper order loaded',
      reason: null,
      ts: null,
      symbol: null,
      provenance: 'Orders are a separate read. None were returned.',
    });
    gaps.push('No paper order was loaded, so the vote bar is not tied to a fill.');
  }
  links.push({
    id: 'risk-paper',
    from: 'risk',
    to: 'paper',
    sameTimestamp: orderMatchesConsensus,
    sameRun: order != null && run != null && order.run_id === run.id,
    label: orderMatchesConsensus
      ? 'Fill timestamp matches the consensus row.'
      : 'No fill shares the consensus timestamp.',
  });
  if (!orderMatchesConsensus && order) {
    gaps.push('No paper order shares the consensus timestamp. The latest fill is shown beside the vote bar, not as its result.');
  }

  nodes.push({
    id: 'ledger',
    stage: 'ledger',
    title: 'Ledger',
    connection: run ? 'ledger' : 'missing',
    summary: run ? `${run.kind} · ${run.symbol ?? 'no symbol'} · ${run.split ?? 'unsplit'}` : 'No run',
    reason: run?.notes ?? null,
    ts: run?.created_at ?? null,
    symbol: run?.symbol ?? null,
    provenance: run ? `Run ${run.id}. Created ${run.created_at}.` : 'No run row.',
  });
  links.push({
    id: 'paper-ledger',
    from: 'paper',
    to: 'ledger',
    sameTimestamp: false,
    sameRun: order != null && run != null && order.run_id === run.id,
    label:
      order != null && run != null && order.run_id === run.id
        ? `Stored on run ${run.id}. The run was not created by this vote bar.`
        : 'The fill is not stored on the loaded run.',
  });

  return {
    nodes,
    links,
    gaps,
    sample: sample || snapshot.meta.mode === 'demo',
  };
}

export function linkMayAnimate(link: TraceLink, sample: boolean): boolean {
  if (link.sameTimestamp) return true;
  return sample && link.sameRun;
}
