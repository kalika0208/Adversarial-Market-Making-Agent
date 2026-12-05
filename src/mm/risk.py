"""Hard risk layer. Sits between strategy logic and the exchange.

Guarantee (proved in SUBMISSION.md, fuzzed in tests/test_risk.py):

    If the resting buy quantity is <= max_pos - q and the resting sell
    quantity is <= max_pos + q, then no sequence of fills can move the
    position outside [-max_pos, +max_pos], because fills on a side are
    bounded by the quantity resting on that side.

This holds even if every resting order fills inside a single step, and it does
not depend on any model, estimate or market assumption.
"""
from __future__ import annotations

from typing import List, Sequence

from .agents.base import BUY, SELL, Quote


def clamp_sizes(sizes: Sequence[int], room: int) -> List[int]:
    """Greedy clamp so sum(result) <= max(room, 0); keeps order (best level first)."""
    out: List[int] = []
    left = max(int(room), 0)
    for s in sizes:
        s = max(int(s), 0)
        take = s if s <= left else left
        out.append(take)
        left -= take
    return out


def sanitize(quotes: Sequence[Quote], position: int, max_pos: int) -> List[Quote]:
    """Final gate: integer, positive, non-crossing, within inventory room.

    Drops anything malformed rather than raising, so a strategy bug can only
    ever reduce quoting, never breach a limit.
    """
    buys = sorted((q for q in quotes if q.side == BUY), key=lambda q: -q.price)
    sells = sorted((q for q in quotes if q.side == SELL), key=lambda q: q.price)
    out: List[Quote] = []
    for side_quotes, room in ((buys, max_pos - position), (sells, max_pos + position)):
        sizes = clamp_sizes([q.qty for q in side_quotes], room)
        for q, s in zip(side_quotes, sizes):
            if s > 0 and q.price > 0 and int(q.price) == q.price:
                out.append(Quote(q.side, int(q.price), int(s), q.post_only))
    best_bid = max((q.price for q in out if q.side == BUY), default=None)
    best_ask = min((q.price for q in out if q.side == SELL), default=None)
    if best_bid is not None and best_ask is not None and best_bid >= best_ask:
        # own quotes would cross: keep the side that reduces inventory
        keep = SELL if position > 0 else BUY
        out = [q for q in out if q.side == keep]
    return out
