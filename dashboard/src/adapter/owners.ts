import type { OwnerId, Vote } from '../types/hive';
import { OWNERS } from '../types/hive';

export interface OwnerCell {
  owner: string;
  name: string;
  title: string;
  role: string;
  votes: Vote[];
  /** Sum of participating weights. Zero means the owner is on probation. */
  weight: number;
  direction: string;
  strength: number;
  probation: boolean;
  /** Vibe and Rooster (Jarvis) sit outside the ring. They are not votes and never enter the agreement. */
  crew: boolean;
  reason: string;
}

const CREW: readonly OwnerCell[] = [
  {
    owner: 'vibe',
    name: 'Vibe',
    title: 'Look',
    role: 'design',
    votes: [],
    weight: 0,
    direction: 'crew',
    strength: 0,
    probation: false,
    crew: true,
    reason: 'Design. Not a voter. This cell never touches the consensus math.',
  },
  {
    owner: 'rooster',
    name: 'Rooster',
    title: 'Jarvis',
    role: 'chief of staff',
    votes: [],
    weight: 0,
    direction: 'crew',
    strength: 0,
    probation: false,
    crew: true,
    reason: 'Assistant. Formerly Jarvis. Not a voter. This cell never touches the consensus math.',
  },
];

const MARK: Record<string, { name: string; title: string }> = {
  manus: { name: 'Manus', title: 'Maestro' },
  claude: { name: 'Claude', title: 'Skeptic' },
  cursor: { name: 'Cursor', title: 'Builder' },
  copilot: { name: 'Copilot', title: 'Wire' },
  grok: { name: 'Grok', title: 'Voice' },
  kronos: { name: 'Kronos', title: 'Forecaster' },
};

/** One cell per owner. Cursor carries the zero-weight indicator voters. */
export function ownerCells(votes: readonly Vote[]): OwnerCell[] {
  const owners = [...OWNERS] as string[];
  for (const vote of votes) {
    if (!owners.includes(vote.owner)) owners.push(vote.owner);
  }
  const voting = owners.map((owner) => {
    const rows = votes.filter((vote) => vote.owner === owner);
    const active = rows.filter((vote) => Number(vote.participates) > 0 && vote.weight > 0);
    const weight = active.reduce((sum, vote) => sum + vote.weight, 0);
    const mark = MARK[owner] ?? { name: owner, title: rows[0]?.role ?? 'voice' };
    const direction = leading(active.length > 0 ? active : rows);
    const pool = active.length > 0 ? active : rows;
    const strength = pool.length ? pool.reduce((sum, vote) => sum + vote.strength, 0) / pool.length : 0;
    const reason = (active[0] ?? rows[0])?.reason ?? 'No vote on this bar.';
    return {
      owner,
      name: mark.name,
      title: mark.title,
      role: rows[0]?.role ?? mark.title.toLowerCase(),
      votes: rows,
      weight,
      direction,
      strength,
      probation: weight <= 0,
      crew: false,
      reason,
    };
  });
  return [...voting, ...CREW];
}

export function isKnownOwner(owner: string): owner is OwnerId {
  return (OWNERS as readonly string[]).includes(owner);
}

function leading(votes: readonly Vote[]): string {
  if (votes.length === 0) return 'flat';
  const score = new Map<string, number>();
  for (const vote of votes) {
    score.set(vote.direction, (score.get(vote.direction) ?? 0) + Math.max(vote.weight, 0));
  }
  const ranked = [...score.entries()].sort((a, b) => b[1] - a[1]);
  if (ranked.length > 1 && ranked[0][1] === ranked[1][1] && ranked[0][1] === 0) return votes[0].direction;
  return ranked[0][0];
}
