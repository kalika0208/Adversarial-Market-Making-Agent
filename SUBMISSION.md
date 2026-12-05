# Problem 3 – Adversarial Market-Making Agent

**Candidate Name:** [FULL NAME]
**Institution & Roll Identifier:** [COLLEGE NAME | ROLL NUMBER]
**GitHub Repository Link:** [URL]
**Target Commit Hash:** [SHA]

## 1. Problem Definition
Quote two-sided liquidity where informed traders know the value one step before resting quotes can react (adverse selection) and a hidden regime multiplies informed-flow and jump rates (toxic flow). Maximise PnL, marked to true value, while never exceeding the 100-lot inventory ceiling against live competing agents.

## 2. Solution Approach
1. The agent sees book, public tape, a lagged noisy reference feed, own fills.
2. It estimates fair value and volatility online.
3. It quotes two levels per side, skewed by inventory.
4. It widens whichever side keeps losing after fills.
5. A risk gate clamps sizes so the ceiling cannot be breached.

Trade-offs: inventory skew costs 14% PnL in the baseline regime but gains 42% in trending markets (ablation). Hard gate rather than soft penalty. Pure Python for auditability; 17 µs decisions make C++ unnecessary here.

## 3. User Interface
Headless. CLI leaderboard; markdown reports in `results/`.

## 4. System Architecture & Technical Approach
Latent value: v(t+1)=v+μ+σε+J (OU drift, Laplace jumps, hidden Markov regime); feed r=v+η.
- Reservation price: f − γσ²τq − quadratic inventory term.
- Half-spread: γσ²τ/2 + ln(1+γ/k)/γ, with k=1/mean trade depth.
- Per-side offsets: g ← clip(g + η(e* − markout)), stochastic approximation on 3-step markouts.
- Variance: Roll-corrected EWMA, E[Δr²]+2E[ΔrₜΔrₜ₋₁], removing feed noise.
- Fair value: jump-aware Kalman level plus 3-feature recursive least squares (book offset, flow imbalance, momentum).
- Book: dict of deques per price plus sorted price list; integer ticks/lots give an exact ledger.

## 5. Invariants, Concurrency & Edge Conditions
- |position| ≤ 100: resting buys ≤ 100−q and sells ≤ 100+q, so fills cannot exceed room even if everything fills in one step.
- Book never crossed, FIFO, self-trade prevention, ledger exactly zero-sum, seed-deterministic.
- 94 tests: 40 differential fuzz runs against a reference book; a deliberately buggy strategy under extreme flow (jump scale 60, size-40 informed orders); reference-feed lag (no look-ahead); translation invariance (price level +40,000 gives identical PnL); eight injected bugs all caught by mutation testing.

## 6. Empirical Benchmarks & Performance Metrics
Python 3.13, numpy 2.5.3, 2 CPUs. Tuned on seeds 0–9 only; below are 80 unseen runs × 10,000 steps (50 named regimes, 30 domain-randomised), five agents each.

| agent | PnL ± SE | Sharpe | max DD | max pos | breaches |
|---|---|---|---|---|---|
| AdaptiveMM | 7421±310 | 22.3 | 187 | 22 | 0 |
| PennyJumper | 6215±1162 | 1.1 | 7608 | 100 | 0 |
| VanillaAS | 5290±217 | 16.9 | 139 | 21 | 0 |
| FixedSpread | 4094±2587 | 0.3 | 15116 | 592 | 60 |
| InventorySkew | 2129±156 | 3.9 | 428 | 31 | 0 |

Paired 95% CIs for AdaptiveMM minus PennyJumper [−1101, 3333] and minus FixedSpread [−1655, 8200] include zero: **the raw-PnL lead over those two is not significant; the risk-adjusted lead is large.** Weakest in "flash" (rank 2.8; VanillaAS higher). FixedSpread's volatile/trending means (and PennyJumper's trending mean) exceed ours, but their medians and tails are far worse.

Latency per decision: p50 17 µs, p99 35 µs, p99.9 65 µs, max 5 ms. Throughput 18.6k steps/s with 4 agents.

Ablation: only markout control (−1965, CI [−2249, −1666]) and inventory skew (Sharpe 25→4.9) matter. RLS, learned k, Kalman, flow/jump guard and breaker show **no significant PnL effect** (all CIs span zero); they remain as insurance, unproven.

## 7. Trade-Off Analysis & Scalability Limits
Limits: needs a reference feed (fallback untested); synthetic market; simple competitors; no fees or latency model.
At 10× scale, cost grows linearly with agents (18.6k → 5.6k steps/s at 40). Bottlenecks: per-agent observation building, repeated depth computation, cancel-replace diffing. Remediation: shared per-step snapshot, incremental depth cache, Rust/C++ matching, agents as separate processes, sharding by instrument.

## 8. AI Assistance Audit Log
Tool: Claude (Anthropic, claude.ai, Sonnet 5.5) drafted code, tests and this report. [Candidate: edit to reflect your own review and changes.]
1. Step loop: the draft reset the public tape after quote application, silently dropping crossing fills from the next observation. Found in review; tape now rotates at step start.
2. "Taper guarantees the ceiling" was false for large sizes (3×30 lots ≈1.8× room). Mutation testing showed no test noticed removing the risk gate; fixed with a property test over every position and oversized configurations.
3. Default γ=0.03 over-skewed quotes; a dev-seed sweep (γ=0.005) lifted PnL 3963→5524.
4. Early dev seeds suggested naive books out-earn us; held-out runs showed variance, not edge, hence the paired CIs.
