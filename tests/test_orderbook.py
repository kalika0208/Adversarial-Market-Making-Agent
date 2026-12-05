"""Order book: unit tests, plus differential fuzzing against a brute-force reference."""
import random

import pytest

from mm.orderbook import BUY, SELL, OrderBook


def test_price_priority_then_time_priority():
    b = OrderBook()
    b.submit(1, SELL, 102, 5)
    b.submit(2, SELL, 101, 5)
    b.submit(3, SELL, 101, 5)  # same price, later
    fills, _ = b.submit(9, BUY, 102, 12)
    assert [(f.price, f.qty, f.maker) for f in fills] == [(101, 5, 2), (101, 5, 3), (102, 2, 1)]
    b.check_invariants()
    assert b.best_ask() == 102 and b.depth(SELL, 1) == [(102, 3)]


def test_partial_fill_rests_remainder_and_trades_at_maker_price():
    b = OrderBook()
    b.submit(1, SELL, 100, 3)
    fills, oid = b.submit(2, BUY, 105, 10)
    assert fills[0].price == 100 and fills[0].qty == 3
    assert oid is not None and b.best_bid() == 105 and b.depth(BUY, 1) == [(105, 7)]


def test_ioc_never_rests_and_post_only_rejects_crossing():
    b = OrderBook()
    b.submit(1, SELL, 100, 3)
    fills, oid = b.submit(2, BUY, 100, 10, ioc=True)
    assert oid is None and b.best_bid() is None
    b.submit(1, SELL, 100, 3)
    fills, oid = b.submit(2, BUY, 100, 5, post_only=True)
    assert fills == [] and oid is None and b.best_bid() is None
    b.check_invariants()


def test_self_trade_prevention_cancels_resting_not_trades():
    b = OrderBook()
    b.submit(1, SELL, 100, 5)
    b.submit(2, SELL, 101, 5)
    fills, _ = b.submit(1, BUY, 101, 5)
    assert [f.maker for f in fills] == [2]  # skipped own order, hit agent 2
    assert all(f.taker != f.maker for f in fills)
    assert b.open_orders(1) == [] or all(o.side == BUY for o in b.open_orders(1))
    b.check_invariants()


def test_cancel_and_level_cleanup():
    b = OrderBook()
    _, o1 = b.submit(1, BUY, 99, 5)
    _, o2 = b.submit(1, BUY, 99, 5)
    assert b.cancel(o1) and not b.cancel(o1)
    assert b.depth(BUY, 1) == [(99, 5)]
    assert b.cancel(o2) and b.best_bid() is None
    b.check_invariants()


@pytest.mark.parametrize("bad", [(0, 100), (-1, 100), (1, 100.5)])
def test_rejects_bad_inputs(bad):
    qty, price = bad
    with pytest.raises(ValueError):
        OrderBook().submit(1, BUY, price, qty)


class RefBook:
    """Obviously-correct O(n) reference with identical semantics."""

    def __init__(self):
        self.orders = []  # [seq, oid, agent, side, price, qty]
        self.seq = 0
        self.oid = 1

    def submit(self, agent, side, price, qty, post_only=False, ioc=False):
        bids = [o for o in self.orders if o[3] == BUY]
        asks = [o for o in self.orders if o[3] == SELL]
        if post_only:
            if side == BUY and asks and min(o[4] for o in asks) <= price:
                return [], None
            if side == SELL and bids and max(o[4] for o in bids) >= price:
                return [], None
        fills, rem = [], qty
        while rem > 0:
            opp = [o for o in self.orders if o[3] == -side]
            if side == BUY:
                opp = [o for o in opp if o[4] <= price]
                opp.sort(key=lambda o: (o[4], o[0]))
            else:
                opp = [o for o in opp if o[4] >= price]
                opp.sort(key=lambda o: (-o[4], o[0]))
            if not opp:
                break
            m = opp[0]
            if m[2] == agent:
                self.orders.remove(m)
                continue
            t = min(rem, m[5])
            m[5] -= t
            rem -= t
            fills.append((m[4], t, m[2]))
            if m[5] == 0:
                self.orders.remove(m)
        oid = None
        if rem > 0 and not ioc:
            self.seq += 1
            oid = self.oid
            self.oid += 1
            self.orders.append([self.seq, oid, agent, side, price, rem])
        return fills, oid

    def cancel(self, oid):
        for o in self.orders:
            if o[1] == oid:
                self.orders.remove(o)
                return True
        return False

    def snapshot(self):
        return sorted((o[1], o[2], o[3], o[4], o[5]) for o in self.orders)


def snapshot(b):
    return sorted((o.oid, o.agent, o.side, o.price, o.qty) for o in b._orders.values())


@pytest.mark.parametrize("seed", range(40))
def test_differential_fuzz(seed):
    rnd = random.Random(seed)
    real, ref = OrderBook(), RefBook()
    live = []
    for _ in range(400):
        if live and rnd.random() < 0.25:
            oid = rnd.choice(live + [10_000])
            assert real.cancel(oid) == ref.cancel(oid)
        else:
            agent, side = rnd.randrange(4), rnd.choice((BUY, SELL))
            price, qty = rnd.randint(95, 105), rnd.randint(1, 9)
            po, ioc = rnd.random() < 0.2, rnd.random() < 0.2
            f1, o1 = real.submit(agent, side, price, qty, post_only=po, ioc=ioc)
            f2, o2 = ref.submit(agent, side, price, qty, post_only=po, ioc=ioc)
            assert [(f.price, f.qty, f.maker) for f in f1] == f2
            assert o1 == o2
            # I4: quantity conservation
            assert sum(f.qty for f in f1) <= qty
        real.check_invariants()
        assert snapshot(real) == ref.snapshot()
        live = [o[1] for o in ref.orders]
