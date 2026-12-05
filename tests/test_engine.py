"""Exchange loop: ledger conservation, determinism, information barrier."""
from dataclasses import replace

import numpy as np

from mm.agents import AdaptiveMM, FixedSpreadMM, PennyJumper, SkewMM
from mm.agents.base import Agent, Quote
from mm.market import NAMED, random_scenario
from mm.sim import Exchange


def field():
    return [AdaptiveMM(), FixedSpreadMM(), SkewMM(), PennyJumper()]


def run(sc="baseline", seed=3, steps=1500, agents=None):
    return Exchange(replace(NAMED[sc], n_steps=steps), seed, agents or field(), 100).run()


def test_ledger_is_zero_sum_and_matches_independent_recomputation():
    for sc in NAMED:
        r = run(sc, seed=11)
        assert r.ledger["sum_cash"] == 0 and r.ledger["sum_pos"] == 0
        for i, log in enumerate(r.fills_log):  # rebuild each account from its fills
            cash = -sum(s * p * q for _, s, p, q in log)
            pos = sum(s * q for _, s, p, q in log)
            assert cash == r.cash[i] and pos == r.pos[i]


def test_equity_is_cash_plus_position_marked_to_latent_value():
    r = run(steps=800)
    for i in range(len(r.names)):
        assert abs(r.equity[i, -1] - (r.cash[i] + r.pos[i] * r.v[-1])) < 1e-6


def test_deterministic_given_seed_and_sensitive_to_seed():
    a, b = run(seed=5), run(seed=5)
    assert a.tape_hash == b.tape_hash and np.array_equal(a.equity, b.equity)
    assert run(seed=6).tape_hash != a.tape_hash


class Probe(Agent):
    name = "probe"

    def __init__(self):
        self.refs, self.ts = [], []

    def act(self, obs):
        self.refs.append(obs.ref_price)
        self.ts.append(obs.t)
        return []


def test_information_barrier_reference_is_lagged_and_noisy():
    """ref[t] must be a function of v[t] (start of step), never of v[t+1]."""
    sc = replace(NAMED["baseline"], n_steps=3000, ref_noise=0.4)
    p = Probe()
    r = Exchange(sc, 9, [p, FixedSpreadMM()], 100).run()
    ref = np.array(p.refs)
    assert p.ts == list(range(3000))
    e_now = ref - r.v[:-1]  # vs value at start of step: pure noise
    e_next = ref - r.v[1:]  # vs value after the step: includes the unseen move
    assert abs(e_now.std() - 0.4) < 0.03
    assert e_next.std() > e_now.std() * 1.15


def test_agents_cannot_see_other_agents_state_or_future():
    seen = []

    class Spy(Agent):
        name = "spy"

        def act(self, obs):
            seen.append(set(Obs_FIELDS) == set(obs.__slots__))
            return []

    from mm.agents.base import Obs

    global Obs_FIELDS
    Obs_FIELDS = ("t", "best_bid", "best_ask", "bids", "asks", "tape", "ref_price",
                  "position", "cash", "fills", "open_orders")
    Exchange(replace(NAMED["baseline"], n_steps=50), 1, [Spy(), FixedSpreadMM()], 100).run()
    assert all(seen)


def test_malformed_quotes_are_rejected_not_crashing():
    class Bad(Agent):
        name = "bad"

        def act(self, obs):
            return [Quote(0, 100, 5), Quote(1, -5, 5), Quote(1, 100, 0), Quote(1, 100, -3),
                    Quote(1, 100.5, 3), Quote(1, 100, 2.5)]

    r = Exchange(replace(NAMED["baseline"], n_steps=100), 1, [Bad(), FixedSpreadMM()], 100).run()
    assert r.rejected[0] > 0 and r.n_fills[0] == 0
    assert r.ledger["sum_cash"] == 0


def test_translation_invariance_no_hardcoded_price_levels():
    """Shifting the whole market by a constant must not change P&L: the
    strategy uses only relative quantities (no lookup tables / price anchors)."""
    base = replace(NAMED["toxic_heavy"], n_steps=2500)
    a = Exchange(base, 21, field(), 100).run()
    b = Exchange(replace(base, start=base.start + 40_000.0), 21, field(), 100).run()
    assert np.allclose(a.equity[0], b.equity[0], atol=1e-6)


def test_runs_on_random_scenarios():
    for s in range(5):
        r = Exchange(random_scenario(s, 800), s, field(), 100).run()
        assert r.ledger["sum_cash"] == 0 and r.ledger["sum_pos"] == 0
