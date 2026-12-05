"""Per-run and aggregate evaluation metrics."""
from __future__ import annotations

from typing import Dict, List, Sequence

import numpy as np

from .sim import RunResult

BLOCK = 200  # steps per Sharpe block
MARKOUT_H = 5


def run_metrics(r: RunResult, max_position: int) -> List[Dict]:
    T = r.equity.shape[1]
    nb = T // BLOCK
    out = []
    for i, name in enumerate(r.names):
        eq = r.equity[i]
        blocks = np.diff(np.concatenate([[0.0], eq[BLOCK - 1::BLOCK][:nb]]))
        sd = blocks.std(ddof=1) if len(blocks) > 1 else 0.0
        sharpe = float(blocks.mean() / sd * np.sqrt(len(blocks))) if sd > 0 else 0.0
        peak = np.maximum.accumulate(np.concatenate([[0.0], eq]))
        dd = float((peak[1:] - eq).max())
        log = r.fills_log[i]
        if log:
            arr = np.array(log, dtype=np.int64)  # t, side, price, qty
            t = arr[:, 0]
            side, price, qty = arr[:, 1], arr[:, 2], arr[:, 3]
            inst = float((side * (r.v[t + 1] - price) * qty).sum() / qty.sum())
            tm = np.minimum(t + 1 + MARKOUT_H, T)
            mo = float((side * (r.v[tm] - price) * qty).sum() / qty.sum())
        else:
            inst = mo = 0.0
        out.append(dict(
            name=name, scenario=r.scenario, seed=r.seed, pnl=float(eq[-1]),
            sharpe=sharpe, maxdd=dd, fills=r.n_fills[i], volume=r.volume[i],
            max_abs_pos=r.max_abs_pos[i], breach=int(r.max_abs_pos[i] > max_position),
            rejected=r.rejected[i], edge=inst, markout=mo,
        ))
    return out


def aggregate(rows: Sequence[Dict]) -> List[Dict]:
    """One summary row per agent over all supplied runs (rank within each run)."""
    names = list(dict.fromkeys(r["name"] for r in rows))
    by_run: Dict[tuple, List[Dict]] = {}
    for r in rows:
        by_run.setdefault((r["scenario"], r["seed"]), []).append(r)
    ranks = {n: [] for n in names}
    for grp in by_run.values():
        order = sorted(grp, key=lambda r: -r["pnl"])
        for k, r in enumerate(order):
            ranks[r["name"]].append(k + 1)
    out = []
    for n in names:
        rs = [r for r in rows if r["name"] == n]
        pnl = np.array([r["pnl"] for r in rs])
        out.append(dict(
            name=n, runs=len(rs), pnl_mean=float(pnl.mean()),
            pnl_se=float(pnl.std(ddof=1) / np.sqrt(len(pnl))) if len(pnl) > 1 else 0.0,
            pnl_median=float(np.median(pnl)), pnl_p5=float(np.percentile(pnl, 5)),
            sharpe=float(np.mean([r["sharpe"] for r in rs])),
            maxdd=float(np.mean([r["maxdd"] for r in rs])),
            win_rate=float(np.mean([k == 1 for k in ranks[n]])),
            mean_rank=float(np.mean(ranks[n])),
            max_abs_pos=int(max(r["max_abs_pos"] for r in rs)),
            breaches=int(sum(r["breach"] for r in rs)),
            fills=float(np.mean([r["fills"] for r in rs])),
            edge=float(np.mean([r["edge"] for r in rs])),
            markout=float(np.mean([r["markout"] for r in rs])),
        ))
    return sorted(out, key=lambda r: -r["pnl_mean"])


def paired_bootstrap(rows: Sequence[Dict], a: str, b: str, n_boot: int = 5000,
                     seed: int = 0) -> Dict:
    """Paired (same scenario+seed) PnL difference a-b with a bootstrap 95% CI."""
    pa = {(r["scenario"], r["seed"]): r["pnl"] for r in rows if r["name"] == a}
    pb = {(r["scenario"], r["seed"]): r["pnl"] for r in rows if r["name"] == b}
    keys = sorted(set(pa) & set(pb))
    d = np.array([pa[k] - pb[k] for k in keys])
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(d), (n_boot, len(d)))
    means = d[idx].mean(axis=1)
    return dict(a=a, b=b, n=len(d), mean=float(d.mean()),
                lo=float(np.percentile(means, 2.5)), hi=float(np.percentile(means, 97.5)),
                p_win=float((d > 0).mean()))


def latency_stats(samples_ns: np.ndarray) -> Dict[str, float]:
    us = samples_ns / 1000.0
    return dict(p50=float(np.percentile(us, 50)), p99=float(np.percentile(us, 99)),
                p999=float(np.percentile(us, 99.9)), max=float(us.max()))
