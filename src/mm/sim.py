"""Exchange loop: agents quote, the latent value moves, flow arrives.

Step t ordering (this is what creates adverse selection):
  1. all agents observe the same snapshot and submit target quotes
  2. quotes are applied in a seeded random agent order (cancel-replace diff;
     unchanged orders keep queue priority)
  3. latent value moves v[t] -> v[t+1]
  4. noise + informed flow executes against the *stale* book
  5. fills are booked; equity is marked to the true latent value

Accounting is integer; every fill moves cash/position between exactly two
accounts, so sum(cash)==0 and sum(position)==0 always (tested independently
from the tape).
"""
from __future__ import annotations

import hashlib
import math
import random
from dataclasses import dataclass, field
from time import perf_counter_ns
from typing import Dict, List, Sequence

import numpy as np

from .agents.base import Agent, MarketInfo, Obs, Quote
from .market import Path, Scenario
from .orderbook import BUY, SELL, OrderBook

COLLAR = 15  # noise market orders sweep at most 15 ticks past the touch
MAX_QUOTES = 8


@dataclass
class RunResult:
    scenario: str
    seed: int
    names: List[str]
    equity: np.ndarray  # (n_agents, T) marked to true latent value
    cash: List[int]
    pos: List[int]
    max_abs_pos: List[int]
    n_fills: List[int]
    volume: List[int]
    rejected: List[int]
    latency_ns: List[List[int]]
    fills_log: List[List[tuple]]  # per agent: (t, my_side, price, qty)
    v: np.ndarray
    regime: np.ndarray
    tape_hash: str
    step_seconds: float
    ledger: Dict[str, int] = field(default_factory=dict)


class Exchange:
    def __init__(self, scenario: Scenario, seed: int, agents: Sequence[Agent],
                 max_position: int = 100, record_latency: bool = True) -> None:
        self.sc = scenario
        self.seed = seed
        self.agents = list(agents)
        self.max_position = max_position
        self.record_latency = record_latency

    def run(self) -> RunResult:
        sc, agents, n = self.sc, self.agents, len(self.agents)
        T = sc.n_steps
        path = Path(sc, self.seed)
        rnd = random.Random(self.seed * 7919 + 13)
        book = OrderBook()
        info = MarketInfo(self.max_position, T)
        for a in agents:
            a.reset(info)
        NOISE, INF = n, n + 1
        cash = [0] * (n + 2)
        pos = [0] * (n + 2)
        max_abs = [0] * n
        n_fills = [0] * n
        volume = [0] * n
        rejected = [0] * n
        pending: List[list] = [[] for _ in range(n)]
        fills_log: List[list] = [[] for _ in range(n)]
        lat: List[list] = [[] for _ in range(n)]
        equity = np.zeros((n, T))
        h = hashlib.sha256()
        tape: List[tuple] = []
        t_cur = 0
        v = path.v

        def book_fill(f) -> None:
            buyer = f.taker if f.taker_side == BUY else f.maker
            seller = f.maker if f.taker_side == BUY else f.taker
            notional = f.price * f.qty
            cash[buyer] -= notional
            cash[seller] += notional
            pos[buyer] += f.qty
            pos[seller] -= f.qty
            tape.append((f.price, f.qty, f.taker_side))
            h.update(b"%d,%d,%d,%d,%d;" % (t_cur, f.price, f.qty, f.taker, f.maker))
            for ag, s in ((f.taker, f.taker_side), (f.maker, -f.taker_side)):
                if ag < n:
                    pending[ag].append((s, f.price, f.qty))
                    fills_log[ag].append((t_cur, s, f.price, f.qty))
                    n_fills[ag] += 1
                    volume[ag] += f.qty
                    if abs(pos[ag]) > max_abs[ag]:
                        max_abs[ag] = abs(pos[ag])

        def execute(agent_id, side, limit, qty) -> None:
            fills, _ = book.submit(agent_id, side, limit, qty, ioc=True)
            for f in fills:
                book_fill(f)

        prev_tape: List[tuple] = []
        t0_all = perf_counter_ns()
        for t in range(T):
            t_cur = t
            prev_tape, tape = tape, []  # last step's public trades -> obs
            bids, asks = book.depth(BUY, 5), book.depth(SELL, 5)
            bb = bids[0][0] if bids else None
            ba = asks[0][0] if asks else None
            ref = float(v[t] + path.ref_noise[t])
            actions: List[List[Quote]] = []
            for i, a in enumerate(agents):
                oo = [(o.side, o.price, o.qty) for o in book.open_orders(i)]
                obs = Obs(t, bb, ba, bids, asks, prev_tape, ref, pos[i], cash[i],
                          pending[i], oo)
                pending[i] = []
                if self.record_latency:
                    t0 = perf_counter_ns()
                    q = a.act(obs)
                    lat[i].append(perf_counter_ns() - t0)
                else:
                    q = a.act(obs)
                actions.append(q)
            order = list(range(n))
            rnd.shuffle(order)
            for i in order:
                self._apply(book, i, actions[i], book_fill, rejected)
            v1 = float(v[t + 1])
            ev = [(0, s, z) for s, z in path.noise_events[t]]
            ev += [(1, 0, z) for z in path.informed_events[t]]
            if len(ev) > 1:
                rnd.shuffle(ev)
            for kind, side, size in ev:
                bb, ba = book.best_bid(), book.best_ask()
                if kind == 0:
                    if side == BUY:
                        if ba is None:
                            continue
                        execute(NOISE, BUY, ba + COLLAR, size)
                    else:
                        if bb is None:
                            continue
                        execute(NOISE, SELL, bb - COLLAR, size)
                else:
                    e = sc.informed_edge
                    if ba is not None and v1 - ba >= e:
                        execute(INF, BUY, int(math.floor(v1 - e)), size)
                    elif bb is not None and bb - v1 >= e:
                        execute(INF, SELL, int(math.ceil(v1 + e)), size)
            for i in range(n):
                equity[i, t] = cash[i] + pos[i] * v1
        elapsed = (perf_counter_ns() - t0_all) / 1e9
        return RunResult(
            scenario=sc.name, seed=self.seed, names=[a.name for a in agents],
            equity=equity, cash=cash[:n], pos=pos[:n], max_abs_pos=max_abs,
            n_fills=n_fills, volume=volume, rejected=rejected, latency_ns=lat,
            fills_log=fills_log, v=v, regime=path.regime, tape_hash=h.hexdigest(),
            step_seconds=elapsed,
            ledger={"sum_cash": sum(cash), "sum_pos": sum(pos),
                    "noise_cash": cash[NOISE], "informed_cash": cash[INF]},
        )

    def _apply(self, book: OrderBook, i: int, quotes: List[Quote], book_fill,
               rejected: List[int]) -> None:
        want: Dict[tuple, int] = {}
        post: Dict[tuple, bool] = {}
        for q in quotes[:MAX_QUOTES]:
            try:
                ok = (q.side in (BUY, SELL) and q.qty > 0 and int(q.qty) == q.qty
                      and int(q.price) == q.price and q.price > 0)
            except (TypeError, ValueError):
                ok = False
            if not ok:
                rejected[i] += 1
                continue
            k = (q.side, int(q.price))
            want[k] = want.get(k, 0) + int(q.qty)
            post[k] = bool(q.post_only)
        kept = set()
        for o in book.open_orders(i):
            k = (o.side, o.price)
            if want.get(k) == o.qty and k not in kept:
                kept.add(k)
            else:
                book.cancel(o.oid)
        for k, qty in want.items():
            if k in kept:
                continue
            fills, oid = book.submit(i, k[0], k[1], qty, post_only=post[k])
            for f in fills:
                book_fill(f)
