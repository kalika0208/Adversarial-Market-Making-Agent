# Yubi Engineering Campus Challenge — Problem 3: Adversarial Market-Making Agent

An automated market maker plus a deterministic exchange simulator to test it against
adverse selection and toxic order flow. Everything (matching engine, market process,
agents, metrics, tests) is in this repo; the only dependencies are `numpy` and `pytest`,
both pinned in `requirements.txt`.

## One-command run

```bash
pip install -r requirements.txt && make run      # sample tournament, ~10 s
# or, hermetic:
docker build -t yubi-mm . && docker run --rm yubi-mm   # tests, then sample tournament
```

`make run` plays the strategy against four competitors on held-out seeds across five named
market regimes plus domain-randomised markets, and prints a leaderboard (PnL, Sharpe,
drawdown, inventory, limit breaches, paired-bootstrap confidence intervals).
`make test` runs the 94 tests. `make bench` runs the full benchmark (~5 min): ablations,
latency percentiles and a scaling table; output is saved to `results/benchmark.md`.

## Execution flow

```
 per step t
 ┌─────────────┐  Obs (book top-5, public tape, lagged noisy ref feed,
 │  Exchange   │  own position/cash/fills)                 ┌──────────────┐
 │  (sim.py)   │ ───────────────────────────────────────▶ │ Agent.act()  │
 │             │ ◀─────────────────────────────────────── │ → [Quote]    │
 └─────┬───────┘   target quotes (side, int price, qty)   └──────────────┘
       │ 1 apply quotes in seeded random agent order (cancel-replace diff,
       │   unchanged orders keep queue priority; post-only rejects crossing)
       │ 2 latent value v moves  (OU drift + diffusion + jumps, hidden toxic regime)
       │ 3 noise + informed flow hit the *stale* book  ← adverse selection happens here
       │ 4 integer ledger updated, equity marked to the TRUE latent value
       ▼
   OrderBook (orderbook.py): price-time priority, integer ticks/lots, STP
```

Agents never see `v`. They see a one-step-lagged noisy reference feed, so informed traders
always hold information that resting quotes cannot yet reflect.

## Layout

```
src/mm/orderbook.py     matching engine (exact integer arithmetic, invariant checker)
src/mm/market.py        latent value, hidden regimes, flow generators, named + random scenarios
src/mm/sim.py           exchange loop, ledger, determinism hash, latency capture
src/mm/risk.py          hard inventory ceiling (model-free guarantee)
src/mm/agents/adaptive.py   the submitted strategy (AdaptiveMM)
src/mm/agents/baselines.py  competitors: FixedSpread, InventorySkew, PennyJumper
src/mm/metrics.py       PnL, block-Sharpe, drawdown, markouts, paired bootstrap
src/mm/tournament.py    seeded parallel tournament, ablations, scaling
src/mm/cli.py           `run` and `bench` commands
tests/                  94 tests (see below)
```

## The strategy in one paragraph

Avellaneda–Stoikov quoting with an online adverse-selection defence: a jump-aware Kalman
filter and a recursive-least-squares model estimate where value is heading from the book
imbalance and aggressor flow; reservation price is skewed by inventory; half-spread comes
from the AS formula with the order-arrival decay `k` estimated from observed trade depth;
two per-side spread offsets are driven by realised 3-step markouts (widen the side that
keeps getting picked off, tighten when flow is benign); a z-scored flow guard and a post-jump
pad cover the first steps of a regime change; a drawdown breaker shrinks and widens quotes;
and a final risk gate makes `|position| ≤ limit` unconditional. Details and results are in
`SUBMISSION.md`.

## Tests (what they prove)

| file | proves |
|---|---|
| `test_orderbook.py` | price-time priority, partial fills, IOC/post-only, self-trade prevention; 40 differential fuzz runs of 400 ops against a brute-force reference book with invariants checked after every op |
| `test_engine.py` | ledger is exactly zero-sum and matches an independent rebuild from fill logs; determinism; **information barrier** (ref feed is lagged, agents see nothing else); malformed quotes rejected; **translation invariance** (shifting the whole price level changes nothing → no hardcoded levels) |
| `test_risk.py` | inventory ceiling holds, including intra-step, for the strategy and for a deliberately buggy one, under extreme flow (jump scale 60, 3 informed orders/step, sizes up to 40) |
| `test_strategy.py` | empty book, flat feed, ±500-tick jumps, never crossing the book, reducing-side-only at the limit, markout controller direction, breaker, every ablation flag |

The suite was itself mutation-tested: eight injected bugs (LIFO queue, no self-trade
prevention, wrong trade price, disabled clamp, wrong sign, ledger error, look-ahead leak,
missing risk gate) are all caught.

## Plugging into a different exchange

The strategy touches only `Obs` and returns `Quote`s. To connect it to another venue or
a different tournament engine, write an adapter that builds `Obs` from that venue's feed and
translates `Quote` into its order messages. **The Yubi tournament's actual wire protocol was not
available while building this, so that adapter is not included.**

## Known limitations (also in SUBMISSION.md)

* The market is synthetic; results show relative behaviour against the included competitors,
  not expected live returns.
* The included competitors are simple. A tournament opponent that models adverse selection
  itself will compress the margins shown here.
* No exchange fees, rebates or latency model; add them in `sim.py` / `AdaptiveMM.target_edge`.
