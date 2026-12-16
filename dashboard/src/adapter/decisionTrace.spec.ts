import { describe, expect, it } from 'vitest';
import { buildDecisionTrace, linkMayAnimate } from './decisionTrace';
import { agreementOf } from './agreement';
import { buildDemoDesk } from './mock';

describe('decision trace', () => {
  const desk = buildDemoDesk();
  const trace = buildDecisionTrace(desk, true);
  const consensus = desk.snapshot.consensus;

  it('keeps crew and weight-zero voters out of the agreement path', () => {
    expect(trace.nodes.filter((node) => node.connection === 'crew').map((node) => node.id)).toEqual([
      'crew-vibe',
      'crew-rooster',
    ]);
    expect(trace.links.some((link) => link.from.startsWith('crew-'))).toBe(false);
    const excluded = desk.snapshot.votes.filter((vote) => vote.weight === 0);
    for (const vote of excluded) {
      expect(trace.links.some((link) => link.from === `vote-${vote.id}`)).toBe(false);
    }
    expect(agreementOf(desk.snapshot.votes).agreement).toBeCloseTo(consensus?.agreement ?? 0, 8);
  });

  it('joins the vote bar to consensus only when the timestamps match', () => {
    const participating = desk.snapshot.votes.filter((vote) => vote.weight > 0 && vote.participates);
    expect(participating.length).toBeGreaterThan(0);
    for (const vote of participating) {
      const link = trace.links.find((item) => item.from === `vote-${vote.id}` && item.to === 'consensus');
      expect(link?.sameTimestamp).toBe(vote.ts === consensus?.ts && vote.symbol === consensus?.symbol);
    }
  });

  it('does not pretend the latest fill came from the latest vote bar', () => {
    const paper = trace.links.find((link) => link.id === 'risk-paper');
    expect(paper?.sameTimestamp).toBe(false);
    expect(paper?.label.toLowerCase()).toContain('no fill shares');
    expect(trace.gaps.some((gap) => gap.toLowerCase().includes('not joined'))).toBe(true);
    const ledger = trace.links.find((link) => link.id === 'paper-ledger');
    expect(ledger?.sameRun).toBe(true);
    expect(ledger?.sameTimestamp).toBe(false);
  });

  it('animates a live handoff only on a shared timestamp, and labels demo motion', () => {
    expect(trace.sample).toBe(true);
    const matched = trace.links.filter((link) => link.sameTimestamp);
    const unmatched = trace.links.filter((link) => !link.sameTimestamp);
    expect(matched.length).toBeGreaterThan(0);
    expect(matched.every((link) => linkMayAnimate(link, false))).toBe(true);
    expect(unmatched.every((link) => linkMayAnimate(link, false))).toBe(false);
    expect(unmatched.some((link) => link.sameRun && linkMayAnimate(link, true))).toBe(true);
  });
});