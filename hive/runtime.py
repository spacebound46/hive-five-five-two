"""Which Python versions Hive will install with.

Prefer 3.13, then 3.12, then 3.11. 3.14 is only a last resort. 3.15 and
newer are refused: the ccxt package builds zlib-ng from source there, and
that build fails on a normal Windows PC.
"""

from __future__ import annotations

PREFERRED: tuple[tuple[int, int], ...] = ((3, 13), (3, 12), (3, 11))
FALLBACK: tuple[tuple[int, int], ...] = ((3, 14),)
SUPPORTED: tuple[tuple[int, int], ...] = PREFERRED + FALLBACK


def supported_version(major: int, minor: int) -> bool:
    return (major, minor) in SUPPORTED


def choose_python(available: list[tuple[int, int]]) -> tuple[int, int] | None:
    """Pick the best installed version. Newer than 3.14 is never chosen."""
    found = set(available)
    for version in SUPPORTED:
        if version in found:
            return version
    return None
