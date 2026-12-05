"""Command line entry point.

    python -m mm.cli run                 # sample evaluation (< 3 min), prints leaderboard
    python -m mm.cli bench               # full benchmark, ablations, latency, scaling
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from typing import Dict, List

import numpy as np

from .metrics import aggregate, latency_stats, paired_bootstrap
from .tournament import (ABLATIONS, MAX_POS, run_grid, scaling_table)

NAMED_SCENARIOS = ["baseline", "toxic_heavy", "volatile", "trending", "flash"]
ME = "AdaptiveMM"

# Seed discipline: parameters were tuned ONLY on named scenarios with seeds 0-5.
# Every reported number below uses seeds that were never used for tuning.
HELDOUT_NAMED_SEEDS = range(1000, 1000 + 10)
HELDOUT_RAND_SEEDS = range(5000, 5000 + 30)

PROFILES = {
    "sample": dict(steps=6000, named_seeds=range(1000, 1004), rand_seeds=range(5000, 5010)),
    "full": dict(steps=10000, named_seeds=HELDOUT_NAMED_SEEDS, rand_seeds=HELDOUT_RAND_SEEDS),
}


def table(aggs: List[Dict]) -> str:
    hdr = ("| agent | PnL mean ± SE | median | p5 | block-Sharpe | max DD | win% | mean rank "
           "| max |pos| | limit breaches | fills/run | 5-step markout |")
    sep = "|" + "---|" * 12
    lines = [hdr, sep]
    for a in aggs:
        lines.append(
            f"| {a['name']} | {a['pnl_mean']:.0f} ± {a['pnl_se']:.0f} | {a['pnl_median']:.0f} "
            f"| {a['pnl_p5']:.0f} | {a['sharpe']:.1f} | {a['maxdd']:.0f} | {100*a['win_rate']:.0f} "
            f"| {a['mean_rank']:.2f} | {a['max_abs_pos']} | {a['breaches']} | {a['fills']:.0f} "
            f"| {a['markout']:.2f} |")
    return "\n".join(lines)


def cmd_run(profile: str, out_dir: str) -> None:
    cfg = PROFILES[profile]
    steps = cfg["steps"]
    t0 = time.time()
    named = [(s, 0) for s in NAMED_SCENARIOS]
    rows, lat, _, n1 = run_grid(named, cfg["named_seeds"], "main", steps)
    rrows, rlat, _, n2 = run_grid([("rand", s) for s in cfg["rand_seeds"]], [0], "main", steps)
    # rand specs encode their parameter seed in the spec; engine seed is fixed 0 -> offset it
    all_rows = rows + rrows
    md = ["# Head-to-head tournament (held-out seeds)\n",
          f"profile={profile}, steps/run={steps}, runs={len(all_rows)//5}, position limit={MAX_POS} lots\n"]
    md.append("## All scenarios pooled\n")
    md.append(table(aggregate(all_rows)))
    for sc in NAMED_SCENARIOS + ["rand"]:
        sel = [r for r in all_rows if (r["scenario"] == sc or (sc == "rand" and r["scenario"].startswith("rand")))]
        md.append(f"\n## {sc}\n")
        md.append(table(aggregate(sel)))
    pb = [paired_bootstrap(all_rows, ME, other) for other in
          ("FixedSpread", "InventorySkew", "PennyJumper", "VanillaAS")]
    md.append("\n## Paired bootstrap: AdaptiveMM minus competitor (PnL per run, 95% CI)\n")
    md.append("| vs | n | mean diff | 95% CI | P(AdaptiveMM higher) |\n|---|---|---|---|---|")
    for p in pb:
        md.append(f"| {p['b']} | {p['n']} | {p['mean']:.0f} | [{p['lo']:.0f}, {p['hi']:.0f}] | {p['p_win']:.2f} |")
    text = "\n".join(md)
    print(text)
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, f"{profile}_leaderboard.md"), "w", encoding="utf-8") as f:
        f.write(text + "\n")
    with open(os.path.join(out_dir, f"{profile}_rows.json"), "w", encoding="utf-8") as f:
        json.dump(all_rows, f)
    print(f"\n[done in {time.time()-t0:.1f}s]")


def cmd_bench(out_dir: str) -> None:
    t0 = time.time()
    cfg = PROFILES["full"]
    steps = cfg["steps"]
    md: List[str] = ["# Full benchmark\n"]

    named = [(s, 0) for s in NAMED_SCENARIOS]
    rows, lat, secs, n1 = run_grid(named, cfg["named_seeds"], "main", steps)
    rrows, rlat, secs2, n2 = run_grid([("rand", s) for s in cfg["rand_seeds"]], [0], "main", steps)
    allr = rows + rrows
    md.append(f"## Tournament, held-out seeds ({len(allr)//5} runs x {steps} steps)\n")
    md.append(table(aggregate(allr)))
    md.append("\n### Per scenario\n")
    for sc in NAMED_SCENARIOS + ["rand"]:
        sel = [r for r in allr if (r["scenario"] == sc or (sc == "rand" and r["scenario"].startswith("rand")))]
        md.append(f"\n**{sc}**\n")
        md.append(table(aggregate(sel)))
    md.append("\n### Paired bootstrap (AdaptiveMM - competitor)\n")
    md.append("| vs | n | mean diff | 95% CI | P(AdaptiveMM higher) |\n|---|---|---|---|---|")
    for other in ("FixedSpread", "InventorySkew", "PennyJumper", "VanillaAS"):
        p = paired_bootstrap(allr, ME, other)
        md.append(f"| {p['b']} | {p['n']} | {p['mean']:.0f} | [{p['lo']:.0f}, {p['hi']:.0f}] | {p['p_win']:.2f} |")

    # latency pooled over all decisions
    md.append("\n## Decision latency per `act()` call (microseconds, pooled)\n")
    md.append("| agent | calls | p50 | p99 | p99.9 | max |\n|---|---|---|---|---|---|")
    pooled: Dict[str, List[np.ndarray]] = {}
    for d in (lat, rlat):
        for n, a in d.items():
            pooled.setdefault(n, []).append(a)
    for n, arrs in pooled.items():
        a = np.concatenate(arrs)
        s = latency_stats(a)
        md.append(f"| {n} | {len(a)} | {s['p50']:.1f} | {s['p99']:.1f} | {s['p999']:.1f} | {s['max']:.0f} |")

    # ablations: each variant vs the same three competitors, same seeds (paired)
    md.append("\n## Ablations (variant vs FixedSpread/InventorySkew/PennyJumper, same seeds)\n")
    ab_rows: List[Dict] = []
    for label in ABLATIONS:
        r1, _, _, _ = run_grid(named, cfg["named_seeds"], f"abl:{label}", steps)
        r2, _, _, _ = run_grid([("rand", s) for s in cfg["rand_seeds"]], [0], f"abl:{label}", steps)
        ab_rows += [r for r in r1 + r2 if r["name"] == label]
    md.append("| variant | PnL mean ± SE | block-Sharpe | max DD | max |pos| | paired Δ PnL vs Full (95% CI) |\n|---|---|---|---|---|---|")
    full = {(r["scenario"], r["seed"]): r["pnl"] for r in ab_rows if r["name"] == "Full"}
    rng = np.random.default_rng(1)
    for a in aggregate(ab_rows):
        mine = {(r["scenario"], r["seed"]): r["pnl"] for r in ab_rows if r["name"] == a["name"]}
        keys = sorted(full)
        d = np.array([mine[k] - full[k] for k in keys])
        bs = d[rng.integers(0, len(d), (4000, len(d)))].mean(axis=1)
        ci = f"{d.mean():.0f} [{np.percentile(bs,2.5):.0f}, {np.percentile(bs,97.5):.0f}]"
        md.append(f"| {a['name']} | {a['pnl_mean']:.0f} ± {a['pnl_se']:.0f} | {a['sharpe']:.1f} | "
                  f"{a['maxdd']:.0f} | {a['max_abs_pos']} | {ci} |")

    md.append("\n### Ablation PnL by scenario (mean over held-out seeds)\n")
    cols = NAMED_SCENARIOS + ["rand"]
    md.append("| variant | " + " | ".join(cols) + " |\n|---|" + "---|" * len(cols))
    for label in ABLATIONS:
        cells = []
        for c in cols:
            v = [r["pnl"] for r in ab_rows if r["name"] == label and
                 (r["scenario"] == c or (c == "rand" and r["scenario"].startswith("rand")))]
            cells.append(f"{np.mean(v):.0f}")
        md.append(f"| {label} | " + " | ".join(cells) + " |")

    md.append("\n## Throughput vs number of agents (single process, 3000 steps)\n")
    md.append("| agents | steps/s |\n|---|---|")
    for r in scaling_table():
        md.append(f"| {r['agents']} | {r['steps_per_s']:.0f} |")

    md.append(f"\n_Environment: Python {sys.version.split()[0]}, numpy {np.__version__}, "
              f"{os.cpu_count()} CPU(s). Total wall time {time.time()-t0:.0f}s._")
    text = "\n".join(md)
    print(text)
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "benchmark.md"), "w", encoding="utf-8") as f:
        f.write(text + "\n")


def main(argv=None) -> None:
    # Windows consoles default to cp1252; reports contain non-ASCII (e.g. "Δ").
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(prog="mm")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--profile", default="sample", choices=list(PROFILES))
    r.add_argument("--out", default="results")
    b = sub.add_parser("bench")
    b.add_argument("--out", default="results")
    a = ap.parse_args(argv)
    if a.cmd == "run":
        cmd_run(a.profile, a.out)
    else:
        cmd_bench(a.out)


if __name__ == "__main__":
    main()