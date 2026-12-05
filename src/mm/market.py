"""Latent-value process and order-flow generators.

Latent value v (ticks, float):  dv_t = mu_t + sigma_r * eps_t + J_t
  * mu_t   : Ornstein-Uhlenbeck drift (persistent, learnable from flow/ref)
  * J_t    : Laplace jumps, arrival probability depends on a HIDDEN
             calm/toxic Markov regime
  * agents never observe v; they see a one-step-lagged noisy reference feed.

Flow:
  * noise    : Poisson market orders, random side, geometric size
  * informed : Poisson arrivals that see v exactly (one step ahead of the
               quotes resting in the book) and only trade when the book is
               mispriced by >= informed_edge. Rate is multiplied in the toxic
               regime -> toxic order flow / adverse selection.
Everything is generated from a seed up-front, so runs are reproducible.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, replace
from typing import List

import numpy as np


@dataclass(frozen=True)
class Scenario:
    name: str = "baseline"
    n_steps: int = 5000
    start: float = 10_000.0
    sigma: float = 0.35
    drift_std: float = 0.04
    drift_theta: float = 0.02
    jump_prob: float = 0.004
    jump_scale: float = 4.0
    p_enter_toxic: float = 0.002
    p_exit_toxic: float = 0.01
    tox_jump_mult: float = 4.0
    tox_sigma_mult: float = 1.5
    noise_rate: float = 0.7
    noise_mean_size: float = 2.5
    informed_rate: float = 0.03
    tox_informed_rate: float = 0.25
    informed_max_size: int = 8
    informed_edge: float = 0.6
    ref_noise: float = 0.4


NAMED = {
    "baseline": Scenario(),
    "toxic_heavy": Scenario(name="toxic_heavy", p_enter_toxic=0.01, p_exit_toxic=0.01,
                            tox_informed_rate=0.35),
    "volatile": Scenario(name="volatile", sigma=0.8, jump_prob=0.008, jump_scale=7.0),
    "trending": Scenario(name="trending", drift_std=0.15, drift_theta=0.005),
    "flash": Scenario(name="flash", jump_prob=0.002, jump_scale=25.0, noise_rate=0.3,
                      tox_informed_rate=0.4),
}


def random_scenario(seed: int, n_steps: int) -> Scenario:
    """Domain-randomised scenario: parameters drawn from broad ranges so a
    strategy cannot be tuned to a single fixed market."""
    r = random.Random(seed)
    lu = lambda a, b: math.exp(r.uniform(math.log(a), math.log(b)))
    return Scenario(
        name=f"rand{seed}",
        n_steps=n_steps,
        sigma=lu(0.15, 1.0),
        drift_std=r.uniform(0.0, 0.12),
        drift_theta=lu(0.005, 0.05),
        jump_prob=lu(0.001, 0.01),
        jump_scale=lu(2.0, 12.0),
        p_enter_toxic=lu(0.0005, 0.01),
        p_exit_toxic=lu(0.005, 0.03),
        tox_jump_mult=r.uniform(2.0, 6.0),
        tox_sigma_mult=r.uniform(1.0, 2.0),
        noise_rate=r.uniform(0.3, 1.2),
        informed_rate=r.uniform(0.01, 0.08),
        tox_informed_rate=r.uniform(0.1, 0.5),
        informed_edge=r.uniform(0.4, 1.0),
        ref_noise=r.uniform(0.1, 0.8),
    )


class Path:
    """Pre-generated randomness for one run."""

    __slots__ = ("v", "regime", "ref_noise", "noise_events", "informed_events")

    def __init__(self, sc: Scenario, seed: int) -> None:
        T = sc.n_steps
        rng = np.random.default_rng(seed)
        # hidden regime chain
        regime = np.zeros(T, dtype=np.int8)
        u = rng.random(T)
        r = 0
        for t in range(T):
            if r == 0 and u[t] < sc.p_enter_toxic:
                r = 1
            elif r == 1 and u[t] < sc.p_exit_toxic:
                r = 0
            regime[t] = r
        tox = regime == 1
        # OU drift
        mu = np.zeros(T)
        if sc.drift_std > 0:
            sd = sc.drift_std * math.sqrt(2 * sc.drift_theta - sc.drift_theta ** 2)
            z = rng.standard_normal(T) * sd
            m = rng.standard_normal() * sc.drift_std
            for t in range(T):
                m = (1 - sc.drift_theta) * m + z[t]
                mu[t] = m
        sig = np.where(tox, sc.sigma * sc.tox_sigma_mult, sc.sigma)
        jp = np.where(tox, sc.jump_prob * sc.tox_jump_mult, sc.jump_prob)
        jumps = (rng.random(T) < jp) * rng.laplace(0.0, sc.jump_scale, T)
        dv = mu + sig * rng.standard_normal(T) + jumps
        self.v = sc.start + np.concatenate([[0.0], np.cumsum(dv)])  # len T+1
        self.regime = regime
        self.ref_noise = rng.normal(0.0, sc.ref_noise, T)
        # noise flow
        n_cnt = rng.poisson(sc.noise_rate, T)
        tot = int(n_cnt.sum())
        sides = np.where(rng.random(tot) < 0.5, 1, -1)
        sizes = 1 + rng.geometric(1.0 / max(sc.noise_mean_size, 1.0), tot) - 1
        off = np.concatenate([[0], np.cumsum(n_cnt)])
        self.noise_events: List[List[tuple]] = [
            list(zip(sides[off[t]:off[t + 1]].tolist(), sizes[off[t]:off[t + 1]].tolist()))
            for t in range(T)
        ]
        # informed flow
        rate = np.where(tox, sc.tox_informed_rate, sc.informed_rate)
        i_cnt = rng.poisson(rate)
        itot = int(i_cnt.sum())
        isz = rng.integers(1, sc.informed_max_size + 1, itot)
        ioff = np.concatenate([[0], np.cumsum(i_cnt)])
        self.informed_events: List[List[int]] = [
            isz[ioff[t]:ioff[t + 1]].tolist() for t in range(T)
        ]
