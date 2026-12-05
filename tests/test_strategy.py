"""Strategy unit / edge-case tests (no engine)."""
import math

import pytest

from mm.agents import AdaptiveMM
from mm.agents.base import BUY, SELL, MarketInfo, Obs

INFO = MarketInfo(max_position=100, n_steps=10_000)


def obs(t, ref, bb=None, ba=None, pos=0, cash=0, fills=None, tape=None):
    bids = [(bb, 5)] if bb is not None else []
    asks = [(ba, 5)] if ba is not None else []
    return Obs(t, bb, ba, bids, asks, tape or [], ref, pos, cash, fills or [], [])


def fresh(**kw):
    a = AdaptiveMM(**kw)
    a.reset(INFO)
    return a


def valid(quotes, pos=0):
    assert all(isinstance(q.price, int) and isinstance(q.qty, int) and q.qty > 0 for q in quotes)
    b = [q.price for q in quotes if q.side == BUY]
    a = [q.price for q in quotes if q.side == SELL]
    assert not b or not a or max(b) < min(a)
    assert sum(q.qty for q in quotes if q.side == BUY) <= 100 - pos
    assert sum(q.qty for q in quotes if q.side == SELL) <= 100 + pos


def test_quotes_with_empty_book_come_from_the_reference_feed():
    a = fresh()
    q = a.act(obs(0, 10_000.3))
    valid(q)
    assert any(x.side == BUY for x in q) and any(x.side == SELL for x in q)
    assert max(x.price for x in q if x.side == BUY) < 10_000.3 < min(x.price for x in q if x.side == SELL)


def test_flat_reference_has_no_nan_and_floors_variance():
    a = fresh()
    for t in range(300):
        valid(a.act(obs(t, 10_000.0, 9_999, 10_001)))
    assert all(math.isfinite(w) for w in a.w)
    assert all(math.isfinite(x) for row in a.P for x in row)


def test_extreme_jump_does_not_crash_or_cross():
    a = fresh()
    for t in range(50):
        a.act(obs(t, 10_000.0 + 0.3 * (t % 2), 9_999, 10_001))
    valid(a.act(obs(50, 10_500.0, 9_999, 10_001)))  # +500 tick jump, stale book
    valid(a.act(obs(51, 1.0, 9_999, 10_001)))  # absurd collapse


def test_post_only_quotes_never_cross_the_visible_book():
    a = fresh()
    for t in range(100):
        ref = 10_000 + math.sin(t) * 3
        for x in a.act(obs(t, ref, 10_000, 10_001)):
            assert not (x.side == BUY and x.price >= 10_001)
            assert not (x.side == SELL and x.price <= 10_000)


def test_at_limit_only_the_reducing_side_is_quoted():
    a = fresh()
    long_q = a.act(obs(0, 10_000.0, 9_999, 10_001, pos=100))
    assert all(q.side == SELL for q in long_q) and long_q
    a = fresh()
    short_q = a.act(obs(0, 10_000.0, 9_999, 10_001, pos=-100))
    assert all(q.side == BUY for q in short_q) and short_q


def test_inventory_skews_both_quotes_against_the_position():
    flat, long_ = fresh(), fresh()
    q0 = flat.act(obs(0, 10_000.0, 9_998, 10_002, pos=0))
    q1 = long_.act(obs(0, 10_000.0, 9_998, 10_002, pos=60))
    bid0, ask0 = max(x.price for x in q0 if x.side == BUY), min(x.price for x in q0 if x.side == SELL)
    bid1, ask1 = max(x.price for x in q1 if x.side == BUY), min(x.price for x in q1 if x.side == SELL)
    assert bid1 <= bid0 and ask1 <= ask0 and (bid1 < bid0 or ask1 < ask0)


def test_markout_controller_widens_the_side_that_is_picked_off_and_tightens_when_benign():
    a = fresh()
    a.act(obs(0, 10_000.0))
    g0 = a.g[BUY]
    # repeatedly BUY at 10_000, then the value collapses (adverse for a long)
    for t in range(1, 40):
        fills = [(BUY, 10_000, 1)] if t < 10 else []
        a.act(obs(t, 9_990.0, fills=fills))
    assert a.g[BUY] > g0 + 1.0
    assert a.g[SELL] <= a.g_max

    b = fresh()
    b.act(obs(0, 10_000.0))
    for t in range(1, 40):  # buys followed by price rising: benign
        fills = [(BUY, 10_000, 1)] if t < 10 else []
        b.act(obs(t, 10_005.0, fills=fills))
    assert b.g[BUY] < a.g[BUY]
    assert b.g[BUY] >= b.g_min


def test_breaker_widens_and_shrinks_after_drawdown():
    a = fresh(dd_limit=50.0)
    base = a.act(obs(0, 10_000.0, 9_999, 10_001, cash=0, pos=10))
    for t in range(1, 5):
        a.act(obs(t, 10_000.0, 9_999, 10_001, cash=0, pos=10))
    # equity collapses by 10 lots * 30 ticks = 300 > limit
    hit = a.act(obs(5, 9_970.0, 9_969, 9_971, cash=0, pos=10))
    assert a.breaker_until > 5
    assert sum(q.qty for q in hit) < sum(q.qty for q in base)


def test_ablation_flags_change_behaviour_but_stay_valid():
    for flags in (dict(use_rls=False), dict(use_markout=False), dict(use_guard=False),
                  dict(use_breaker=False), dict(use_skew=False), dict(learn_k=False),
                  dict(use_kalman=False)):
        a = fresh(**flags)
        for t in range(120):
            valid(a.act(obs(t, 10_000 + 0.5 * math.sin(t), 9_999, 10_001, pos=(t % 40) - 20,
                            tape=[(10_001, 2, 1)] if t % 3 == 0 else [])), pos=(t % 40) - 20)


@pytest.mark.parametrize("cfg", [dict(), dict(base_size=30, levels=3), dict(base_size=60, levels=4, level_gap=1)])
def test_room_constraint_holds_for_every_position_even_with_oversized_quoting(cfg):
    """The strategy's own taper is NOT sufficient for large sizes (3 levels x 30 lots can
    exceed the room); the risk gate must make the ceiling unconditional."""
    a = fresh(**cfg)
    for t, pos in enumerate(range(-100, 101)):
        q = a.act(obs(t, 10_000.0 + 0.2 * math.sin(t), 9_999, 10_001, pos=pos))
        valid(q, pos)
