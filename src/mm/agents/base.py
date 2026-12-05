"""Agent interface. A market-making agent is a pure function of observations.

To plug the strategy into a different exchange, only an adapter that builds
`Obs` and consumes `Quote`s is needed; no strategy code touches the engine.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import List, NamedTuple, Optional, Tuple

BUY = 1
SELL = -1


class Quote(NamedTuple):
    side: int
    price: int  # integer ticks
    qty: int  # integer lots
    post_only: bool = True


@dataclass(frozen=True)
class MarketInfo:
    max_position: int  # lots; the nominal inventory limit
    n_steps: int


class Obs:
    """Everything an agent may see at the start of step `t`."""

    __slots__ = (
        "t", "best_bid", "best_ask", "bids", "asks", "tape", "ref_price",
        "position", "cash", "fills", "open_orders",
    )

    def __init__(self, t, best_bid, best_ask, bids, asks, tape, ref_price,
                 position, cash, fills, open_orders):
        self.t = t
        self.best_bid: Optional[int] = best_bid
        self.best_ask: Optional[int] = best_ask
        self.bids: List[Tuple[int, int]] = bids  # [(price, qty)] best first
        self.asks: List[Tuple[int, int]] = asks
        # public trades of the previous step: (price, qty, aggressor_side)
        self.tape: List[Tuple[int, int, int]] = tape
        # external reference feed: lagged, noisy view of the latent value
        self.ref_price: float = ref_price
        self.position: int = position
        self.cash: int = cash
        # own fills since last obs: (my_side, price, qty)
        self.fills: List[Tuple[int, int, int]] = fills
        self.open_orders: List[Tuple[int, int, int]] = open_orders


class Agent:
    name = "agent"

    def reset(self, info: MarketInfo) -> None:  # pragma: no cover - trivial
        self.info = info

    def act(self, obs: Obs) -> List[Quote]:  # pragma: no cover - interface
        raise NotImplementedError
