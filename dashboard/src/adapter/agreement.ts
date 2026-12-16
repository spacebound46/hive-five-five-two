import type { Vote, VoteDirection } from '../types/hive';

export interface Agreement {
  direction: VoteDirection | 'flat';
  agreement: number;
  threshold: number;
  longWeight: number;
  totalWeight: number;
}

/**
 * Same rule as `hive.signals.consensus.consensus`.
 * Flat votes stay in the denominator. Weight-zero rows are omitted.
 * The long side is `weight * strength`.
 */
export function agreementOf(votes: readonly Pick<Vote, 'direction' | 'weight' | 'strength' | 'participates'>[], threshold = 0.6): Agreement {
  const active = votes.filter((vote) => Number(vote.participates) > 0 && vote.weight > 0);
  const total = active.reduce((sum, vote) => sum + vote.weight, 0);
  if (total <= 0) {
    return { direction: 'flat', agreement: 0, threshold, longWeight: 0, totalWeight: 0 };
  }
  const longWeight = active
    .filter((vote) => vote.direction === 'long')
    .reduce((sum, vote) => sum + vote.weight * vote.strength, 0);
  const shortWeight = active
    .filter((vote) => vote.direction === 'short')
    .reduce((sum, vote) => sum + vote.weight * vote.strength, 0);
  const longRatio = longWeight / total;
  const shortRatio = shortWeight / total;
  if (longRatio + 1e-12 >= threshold) {
    return { direction: 'long', agreement: longRatio, threshold, longWeight, totalWeight: total };
  }
  if (shortRatio + 1e-12 >= threshold) {
    return { direction: 'short', agreement: shortRatio, threshold, longWeight, totalWeight: total };
  }
  return {
    direction: 'flat',
    agreement: Math.max(longRatio, shortRatio),
    threshold,
    longWeight,
    totalWeight: total,
  };
}
