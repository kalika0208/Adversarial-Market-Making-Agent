"""Price-time priority limit order book.

All prices are integer ticks and all quantities integer lots, so accounting is
exact (no floating point anywhere in the matching or ledger path).

Invariants (checked by `check_invariants`, fuzzed in tests/test_orderbook.py):
  I1  best_bid < best_ask after every operation (book is never crossed)
  I2  every resting order has qty > 0; no empty price levels exist
  I3  FIFO within a price level; better price always matches first
  I4  sum of fill quantities == quantity removed from the resting side
  I5  an agent never trades with itself (self-trade prevention cancels the
      resting order instead)
"""
from __future__ import annotations

from bisect import bisect_left, insort
from collections import deque
from dataclasses import dataclass
from typing import Deque, Dict, List, Optional, Tuple

BUY = 1
SELL = -1


@dataclass(slots=True, eq=False)
class Order:
    oid: int
    agent: int
    side: int
    price: int
    qty: int  # remaining quantity


@dataclass(slots=True)
class Fill:
    price: int
    qty: int
    taker: int
    maker: int
    taker_side: int


class OrderBook:
    def __init__(self) -> None:
        self._lv: Dict[int, Dict[int, Deque[Order]]] = {BUY: {}, SELL: {}}
        self._px: Dict[int, List[int]] = {BUY: [], SELL: []}  # ascending
        self._orders: Dict[int, Order] = {}
        self._by_agent: Dict[int, Dict[int, None]] = {}  # insertion-ordered set
        self._next = 1

    # ------------------------------------------------------------ queries
    def best_bid(self) -> Optional[int]:
        px = self._px[BUY]
        return px[-1] if px else None

    def best_ask(self) -> Optional[int]:
        px = self._px[SELL]
        return px[0] if px else None

    def depth(self, side: int, n: int) -> List[Tuple[int, int]]:
        px = self._px[side]
        out: List[Tuple[int, int]] = []
        it = reversed(px) if side == BUY else iter(px)
        lv = self._lv[side]
        for p in it:
            if len(out) >= n:
                break
            out.append((p, sum(o.qty for o in lv[p])))
        return out

    def open_orders(self, agent: int) -> List[Order]:
        return [self._orders[o] for o in self._by_agent.get(agent, ())]

    def __len__(self) -> int:
        return len(self._orders)

    # ----------------------------------------------------------- mutation
    def submit(
        self,
        agent: int,
        side: int,
        price: int,
        qty: int,
        post_only: bool = False,
        ioc: bool = False,
    ) -> Tuple[List[Fill], Optional[int]]:
        """Match against the opposite side, then rest any remainder.

        Returns (fills, resting_oid). post_only orders that would cross are
        rejected whole (no fills, oid None). IOC orders never rest.
        """
        if side not in (BUY, SELL):
            raise ValueError("bad side")
        if qty <= 0 or int(qty) != qty or int(price) != price:
            raise ValueError("price/qty must be positive integers")
        fills: List[Fill] = []
        opp = -side
        if post_only:
            bb, ba = self.best_bid(), self.best_ask()
            if (side == BUY and ba is not None and ba <= price) or (
                side == SELL and bb is not None and bb >= price
            ):
                return fills, None
        remaining = qty
        opx, olv = self._px[opp], self._lv[opp]
        while remaining > 0 and opx:
            best = opx[0] if opp == SELL else opx[-1]
            if (side == BUY and best > price) or (side == SELL and best < price):
                break
            q = olv[best]
            while q and remaining > 0:
                m = q[0]
                if m.agent == agent:  # self-trade prevention: cancel resting
                    q.popleft()
                    self._drop(m)
                    continue
                t = remaining if remaining < m.qty else m.qty
                m.qty -= t
                remaining -= t
                fills.append(Fill(best, t, agent, m.agent, side))
                if m.qty == 0:
                    q.popleft()
                    self._drop(m)
            if not q:
                del olv[best]
                if opp == SELL:
                    opx.pop(0)
                else:
                    opx.pop()
        oid = None
        if remaining > 0 and not ioc:
            oid = self._rest(agent, side, price, remaining)
        return fills, oid

    def cancel(self, oid: int) -> bool:
        o = self._orders.get(oid)
        if o is None:
            return False
        lv = self._lv[o.side]
        q = lv[o.price]
        q.remove(o)
        if not q:
            del lv[o.price]
            px = self._px[o.side]
            del px[bisect_left(px, o.price)]
        self._drop(o)
        return True

    # ----------------------------------------------------------- internal
    def _rest(self, agent: int, side: int, price: int, qty: int) -> int:
        oid = self._next
        self._next += 1
        o = Order(oid, agent, side, price, qty)
        lv = self._lv[side]
        q = lv.get(price)
        if q is None:
            q = lv[price] = deque()
            insort(self._px[side], price)
        q.append(o)
        self._orders[oid] = o
        self._by_agent.setdefault(agent, {})[oid] = None
        return oid

    def _drop(self, o: Order) -> None:
        del self._orders[o.oid]
        del self._by_agent[o.agent][o.oid]

    # --------------------------------------------------------- test hooks
    def check_invariants(self) -> None:
        seen = 0
        for side in (BUY, SELL):
            px, lv = self._px[side], self._lv[side]
            assert px == sorted(px) and len(set(px)) == len(px), "price index"
            assert set(px) == set(lv), "index/levels mismatch"
            for p, q in lv.items():
                assert q, "empty level"
                for o in q:
                    assert o.qty > 0 and o.price == p and o.side == side
                    assert self._orders[o.oid] is o
                    seen += 1
        assert seen == len(self._orders), "orphan orders"
        bb, ba = self.best_bid(), self.best_ask()
        assert bb is None or ba is None or bb < ba, "crossed book"
        n = sum(len(v) for v in self._by_agent.values())
        assert n == len(self._orders), "agent index"
