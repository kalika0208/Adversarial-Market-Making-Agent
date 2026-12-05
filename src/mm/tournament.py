"""Seeded, parallel head-to-head tournament + ablation + scaling harness."""
from __future__ import annotations

import os
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from typing import Dict, List, Sequence, Tuple

import numpy as np

from .agents import AdaptiveMM, Agent, FixedSpreadMM, PennyJumper, SkewMM
from .market import NAMED, Scenario, random_scenario
from .metrics import run_metrics
from .sim import Exchange

MAX_POS = 100

ABLATIONS = {
    "Full": {},
    "-RLS fair value": dict(use_rls=False),
    "-markout control": dict(use_markout=False),
    "-flow/jump guard": dict(use_guard=False),
    "-breaker": dict(use_breaker=False),
    "-inventory skew": dict(use_skew=False),
    "-learned k": dict(learn_k=False),
    "-Kalman level": dict(use_kalman=False),
}
VANILLA = dict(use_rls=False, use_markout=False, use_guard=False, use_breaker=False,
               learn_k=False)


def competitors() -> List[Agent]:
    return [FixedSpreadMM(), SkewMM(), PennyJumper()]


def make_field(kind: str) -> List[Agent]:
    if kind == "main":
        return [AdaptiveMM(), *competitors(), AdaptiveMM(name="VanillaAS", **VANILLA)]
    if kind.startswith("abl:"):
        label = kind[4:]
        return [AdaptiveMM(name=label, **ABLATIONS[label]), *competitors()]
    raise ValueError(kind)


def _scenario(spec: Tuple[str, int], steps: int) -> Scenario:
    kind, seed = spec
    if kind == "rand":
        return random_scenario(seed, steps)
    return replace(NAMED[kind], n_steps=steps)


def _task(args) -> Tuple[List[Dict], Dict[str, np.ndarray], float]:
    spec, seed, kind, steps = args
    if spec[0] == "rand":
        seed = spec[1]  # independent path randomness per random scenario
    sc = _scenario(spec, steps)
    agents = make_field(kind)
    res = Exchange(sc, seed, agents, MAX_POS).run()
    rows = run_metrics(res, MAX_POS)
    lat = {n: np.asarray(l, dtype=np.int64) for n, l in zip(res.names, res.latency_ns)}
    return rows, lat, res.step_seconds


def run_grid(specs: Sequence[Tuple[str, int]], seeds: Sequence[int], kind: str, steps: int,
             workers: int | None = None):
    tasks = [(s, seed, kind, steps) for s in specs for seed in seeds]
    workers = workers or os.cpu_count() or 1
    t0 = time.time()
    if workers > 1 and len(tasks) > 1:
        with ProcessPoolExecutor(max_workers=workers) as ex:
            out = list(ex.map(_task, tasks, chunksize=1))
    else:
        out = [_task(t) for t in tasks]
    rows = [r for o in out for r in o[0]]
    lat: Dict[str, List[np.ndarray]] = {}
    for o in out:
        for n, a in o[1].items():
            lat.setdefault(n, []).append(a)
    lat_all = {n: np.concatenate(v) for n, v in lat.items()}
    return rows, lat_all, time.time() - t0, len(tasks) * steps


def scaling_table(steps: int = 3000, sizes=(4, 10, 20, 40)) -> List[Dict]:
    """Single-process throughput vs number of competing agents."""
    out = []
    sc = replace(NAMED["baseline"], n_steps=steps)
    for n in sizes:
        field: List[Agent] = [AdaptiveMM()]
        pool = [FixedSpreadMM, SkewMM, PennyJumper]
        while len(field) < n:
            field.append(pool[len(field) % 3](name=f"c{len(field)}"))
        t0 = time.perf_counter()
        r = Exchange(sc, 1, field, MAX_POS, record_latency=False).run()
        dt = time.perf_counter() - t0
        out.append(dict(agents=n, steps_per_s=steps / dt, fills=int(sum(r.n_fills))))
    return out
