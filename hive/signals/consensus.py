"""Weighted agreement.

Flat votes sit in the denominator, so an abstention does not count as a
yes. Weight-zero voters are omitted here and only show up in the log.
Agreement uses ``weight * strength`` on the long side.
"""

from __future__ import annotations

from dataclasses import dataclass

from hive.config import AI_ROLES, VOTER_OWNERS


@dataclass(frozen=True)
class Vote:
    voter: str
    owner: str
    role: str
    direction: str
    weight: float
    strength: float
    reason: str
    participates: bool

    def to_dict(self, timestamp: str, symbol: str) -> dict:
        return {
            "ts": timestamp,
            "symbol": symbol,
            "voter": self.voter,
            "owner": self.owner,
            "role": self.role,
            "direction": self.direction,
            "weight": self.weight,
            "strength": self.strength,
            "reason": self.reason,
            "participates": self.participates,
        }


@dataclass(frozen=True)
class Consensus:
    direction: str
    agreement: float
    threshold: float
    long_weight: float
    total_weight: float

    @property
    def allows_long(self) -> bool:
        return self.direction == "long" and self.agreement + 1e-12 >= self.threshold


def make_vote(voter: str, direction: str, weight: float, strength: float, reason: str) -> Vote:
    participates = weight > 0 and direction in {"long", "short", "flat"}
    return Vote(
        voter=voter,
        owner=VOTER_OWNERS[voter],
        role=AI_ROLES[VOTER_OWNERS[voter]],
        direction=direction,
        weight=float(weight),
        strength=float(strength),
        reason=reason,
        participates=participates and weight > 0,
    )


def consensus(votes: list[Vote], min_agreement: float = 0.6) -> Consensus:
    active = [vote for vote in votes if vote.participates and vote.weight > 0]
    total = sum(vote.weight for vote in active)
    if total <= 0:
        return Consensus("flat", 0.0, min_agreement, 0.0, 0.0)
    long_weight = sum(vote.weight * vote.strength for vote in active if vote.direction == "long")
    short_weight = sum(vote.weight * vote.strength for vote in active if vote.direction == "short")
    long_ratio = long_weight / total
    short_ratio = short_weight / total
    if long_ratio + 1e-12 >= min_agreement:
        return Consensus("long", long_ratio, min_agreement, long_weight, total)
    if short_ratio + 1e-12 >= min_agreement:
        return Consensus("short", short_ratio, min_agreement, long_weight, total)
    return Consensus("flat", max(long_ratio, short_ratio), min_agreement, long_weight, total)
