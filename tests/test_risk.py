"""Risk invariants: the position ceiling is a hard guarantee, not a statistical one."""
import random
from dataclasses import replace

import pytest

from mm import risk
from mm.agents import AdaptiveMM, FixedSpreadMM, PennyJumper, SkewMM
from mm.agents.base import BUY, SELL, Agent, Quote
from mm.market import NAMED, Scenario, random_scenario
from mm.sim import Exchange

LIMIT = 100


def test_clamp_sizes_never_exceeds_room_and_preserves_priority():
    rnd = random.Random(0)
    for _ in range(2000):
        sizes = [rnd.randint(-3, 50) for _ in range(rnd.randint(0, 6))]
        room = rnd.randint(-20, 120)
        out = risk.clamp_sizes(sizes, room)
        assert sum(out) <= max(room, 0)
        assert all(0 <= o <= max(s, 0) for o, s in zip(out, sizes))
        if sum(max(s, 0) for s in sizes) <= max(room, 0):
            assert out == [max(s, 0) for s in sizes]


def test_sanitize_fuzz_room_and_no_self_cross():
    rnd = random.Random(1)
    for _ in range(3000):
        pos = rnd.randint(-LIMIT, LIMIT)
        qs = [Quote(rnd.choice((BUY, SELL)), rnd.choice([rnd.randint(-5, 120), rnd.random() * 100]),
                    rnd.choice([rnd.randint(-5, 60), 2.5]), True) for _ in range(rnd.randint(0, 8))]
        out = risk.sanitize(qs, pos, LIMIT)
        assert sum(q.qty for q in out if q.side == BUY) <= LIMIT - pos
        assert sum(q.qty for q in out if q.side == SELL) <= LIMIT + pos
        assert all(isinstance(q.price, int) and isinstance(q.qty, int) and q.qty > 0 and q.price > 0
                   for q in out)
        bids = [q.price for q in out if q.side == BUY]
        asks = [q.price for q in out if q.side == SELL]
        assert not bids or not asks or max(bids) < min(asks)


class Garbage(Agent):
    """Strategy bug simulator: wild, huge, one-sided quotes - but through the risk gate."""
    name = "garbage"

    def __init__(self, seed):
        self.r = random.Random(seed)

    def act(self, obs):
        raw = []
        for _ in range(8):
            side = self.r.choice((BUY, SELL))
            mid = obs.ref_price + self.r.uniform(-3, 3)
            raw.append(Quote(side, int(mid + (-1 if side == BUY else 1) * self.r.uniform(0, 1.5)),
                             self.r.randint(1, 500), False))
        return risk.sanitize(raw, obs.position, LIMIT)


EXTREME = Scenario(name="extreme", n_steps=1500, sigma=1.5, jump_prob=0.05, jump_scale=60.0,
                   p_enter_toxic=0.05, p_exit_toxic=0.02, tox_informed_rate=3.0,
                   informed_rate=1.0, informed_max_size=40, noise_rate=3.0, noise_mean_size=8)


@pytest.mark.parametrize("seed", range(12))
def test_limit_holds_for_a_buggy_strategy_under_extreme_flow(seed):
    r = Exchange(replace(EXTREME, name=f"x{seed}"), seed, [Garbage(seed), FixedSpreadMM(),
                                                          PennyJumper()], LIMIT).run()
    assert r.max_abs_pos[0] <= LIMIT  # includes intra-step peaks


@pytest.mark.parametrize("seed", range(10))
def test_adaptive_never_breaches_across_random_and_extreme_markets(seed):
    for sc in (random_scenario(seed, 2000), replace(EXTREME, name=f"e{seed}")):
        r = Exchange(sc, seed, [AdaptiveMM(), FixedSpreadMM(), SkewMM(), PennyJumper()], LIMIT).run()
        assert r.max_abs_pos[0] <= LIMIT, sc.name
        assert r.rejected[0] == 0


def test_adaptive_alone_in_a_one_sided_market_stops_at_limit():
    """Adversary that only buys (drift huge): inventory must saturate at -LIMIT, not beyond."""
    sc = replace(NAMED["trending"], n_steps=2500, drift_std=1.5, drift_theta=0.0005,
                 noise_rate=0.0, informed_rate=1.5, tox_informed_rate=1.5, informed_max_size=30)
    r = Exchange(sc, 4, [AdaptiveMM(base_size=30, levels=3)], LIMIT).run()
    assert r.max_abs_pos[0] <= LIMIT


def test_position_never_exceeds_limit_at_every_step_not_just_at_end():
    sc = replace(EXTREME, n_steps=600)
    a = AdaptiveMM()
    r = Exchange(sc, 2, [a, FixedSpreadMM()], LIMIT).run()
    # reconstruct position path from fills (independent of the engine's own tracker)
    pos, worst = 0, 0
    for _, s, p, q in sorted(r.fills_log[0]):
        pos += s * q
        worst = max(worst, abs(pos))
    assert worst <= LIMIT
