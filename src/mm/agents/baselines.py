"""Competitor strategies used for head-to-head evaluation."""
from __future__ import annotations

import math
from typing import List

from .base import BUY, SELL, Agent, MarketInfo, Obs, Quote


class FixedSpreadMM(Agent):
    """Naive: symmetric +-half around the reference, no inventory control."""

    def __init__(self, half: float = 2.0, size: int = 5, name: str = "FixedSpread") -> None:
        self.half, self.size, self.name = half, size, name

    def act(self, obs: Obs) -> List[Quote]:
        r = obs.ref_price
        return [
            Quote(BUY, int(math.floor(r - self.half)), self.size),
            Quote(SELL, int(math.ceil(r + self.half)), self.size),
        ]


class SkewMM(Agent):
    """Linear inventory skew, hard stop at the limit; fair value = reference."""

    def __init__(self, half: float = 2.0, size: int = 5, skew: float = 0.06,
                 name: str = "InventorySkew") -> None:
        self.half, self.size, self.skew, self.name = half, size, skew, name

    def act(self, obs: Obs) -> List[Quote]:
        q, lim = obs.position, self.info.max_position
        r = obs.ref_price - self.skew * q
        out: List[Quote] = []
        if q < lim:
            out.append(Quote(BUY, int(math.floor(r - self.half)), min(self.size, lim - q)))
        if q > -lim:
            out.append(Quote(SELL, int(math.ceil(r + self.half)), min(self.size, lim + q)))
        return out


class PennyJumper(Agent):
    """Improves the touch by one tick whenever the reference shows >= min_edge."""

    def __init__(self, size: int = 3, min_edge: float = 0.5, name: str = "PennyJumper") -> None:
        self.size, self.min_edge, self.name = size, min_edge, name

    def act(self, obs: Obs) -> List[Quote]:
        q, lim, r = obs.position, self.info.max_position, obs.ref_price
        out: List[Quote] = []
        bb, ba = obs.best_bid, obs.best_ask
        bid = (bb + 1) if bb is not None else int(math.floor(r - 2))
        ask = (ba - 1) if ba is not None else int(math.ceil(r + 2))
        if bb is not None and ba is not None and ba - bb <= 2:
            bid, ask = bb, ba  # no room to improve: join
        if r - bid >= self.min_edge and q < lim:
            out.append(Quote(BUY, bid, min(self.size, lim - q)))
        if ask - r >= self.min_edge and q > -lim:
            out.append(Quote(SELL, ask, min(self.size, lim + q)))
        return out
