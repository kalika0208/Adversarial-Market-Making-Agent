"""AdaptiveMM: Avellaneda-Stoikov quoting + online adverse-selection defence.

Pipeline per step (all state is learned online; nothing is tuned to a path):

 1. FAIR VALUE   f = ref + clamp(w . x),  x = [mid-ref, signed-flow, d_ref]
                 w learned by recursive least squares (forgetting factor) on the
                 target ref[t+1]-ref[t]  -> learns how much the book and the
                 aggressor flow reveal about where value is going.
 2. VOLATILITY   Roll-style estimator  var = E[dref^2] + 2 E[dref_t dref_t-1]
                 (strips the reference-feed noise, whose lag-1 autocovariance
                 is exactly -noise_var).
 3. QUOTE        reservation r = f - gamma var tau q            (inventory skew)
                 half-spread d0 = gamma var tau / 2 + ln(1+gamma/k)/gamma
                 with k estimated from the depth of observed aggressive trades.
 4. ADVERSE SEL. per-side spread offsets g_bid/g_ask updated by stochastic
                 approximation on realised H-step markouts
                    g <- clip(g + lr (target_edge - markout))
                 -> widens the side that keeps getting picked off, tightens when
                 flow is benign. Plus a z-scored flow guard and a post-jump pad.
 5. RISK         drawdown breaker (wide + small), then risk.sanitize() enforces
                 the inventory ceiling as a hard invariant.
"""
from __future__ import annotations

import math
from collections import deque
from typing import Deque, List, Tuple

from .. import risk
from .base import BUY, SELL, Agent, MarketInfo, Obs, Quote


class AdaptiveMM(Agent):
    def __init__(
        self,
        name: str = "AdaptiveMM",
        gamma: float = 0.005,
        tau: float = 20.0,
        base_size: int = 4,
        levels: int = 2,
        level_gap: int = 2,
        min_half: float = 1.0,
        inv_quad: float = 3.0,
        target_edge: float = 0.3,
        g_lr: float = 0.03,
        g_min: float = -1.0,
        g_max: float = 6.0,
        markout_h: int = 3,
        rls_lambda: float = 0.998,
        rls_init: float = 10.0,
        adj_cap_sigmas: float = 5.0,
        var_halflife: float = 60.0,
        var_floor: float = 0.02,
        flow_decay: float = 0.6,
        guard_z0: float = 2.0,
        guard_gain: float = 0.5,
        jump_z: float = 4.0,
        jump_gain: float = 0.5,
        jump_decay: float = 0.7,
        pad_cap: float = 8.0,
        dd_limit: float = 400.0,
        dd_window: int = 500,
        breaker_cooldown: int = 60,
        k_fixed: float = 0.7,
        k_halflife: float = 100.0,
        k_bounds: Tuple[float, float] = (0.15, 3.0),
        use_rls: bool = True,
        use_markout: bool = True,
        use_guard: bool = True,
        use_breaker: bool = True,
        use_skew: bool = True,
        learn_k: bool = True,
        use_kalman: bool = True,
    ) -> None:
        self.name = name
        self.p = dict(locals())
        del self.p["self"], self.p["name"]
        self.__dict__.update({k: v for k, v in self.p.items()})

    # ------------------------------------------------------------------
    def reset(self, info: MarketInfo) -> None:
        self.info = info
        self.max_pos = info.max_position
        self.w = [0.0, 0.0, 0.0]
        self.P = [[self.rls_init if i == j else 0.0 for j in range(3)] for i in range(3)]
        self.prev_x = None
        self.prev_ref = None
        self.L = None  # Kalman level estimate of the latent value
        self.Pk = 1.0
        self.prev_L = None
        self.y_prev = 0.0
        self.m2 = 0.2
        self.c1 = 0.0
        self.a_var = 1.0 - 0.5 ** (1.0 / self.var_halflife)
        self.a_k = 1.0 - 0.5 ** (1.0 / self.k_halflife)
        self.imb = 0.0
        self.imb_var = 4.0
        self.k_depth = 1.0 / self.k_fixed
        self.g = {BUY: 0.0, SELL: 0.0}
        self.pending: Deque[Tuple[int, int, int]] = deque()
        self.prev_mid = None
        self.pad = 0.0
        self.peak = deque()  # (t, equity) monotone deque for rolling max
        self.breaker_until = -1
        self.n_obs = 0

    # ------------------------------------------------------------------
    def _rls(self, x: List[float], y: float) -> None:
        P, w, lam = self.P, self.w, self.rls_lambda
        Px = [P[i][0] * x[0] + P[i][1] * x[1] + P[i][2] * x[2] for i in range(3)]
        den = lam + x[0] * Px[0] + x[1] * Px[1] + x[2] * Px[2]
        k = [Px[i] / den for i in range(3)]
        err = y - (w[0] * x[0] + w[1] * x[1] + w[2] * x[2])
        for i in range(3):
            w[i] += k[i] * err
        for i in range(3):
            for j in range(3):
                P[i][j] = (P[i][j] - k[i] * Px[j]) / lam
        for i in range(3):  # keep covariance bounded (numerical safety)
            if P[i][i] > 1e3:
                P[i][i] = 1e3

    # ------------------------------------------------------------------
    def act(self, obs: Obs) -> List[Quote]:
        t, ref = obs.t, obs.ref_price
        bb, ba = obs.best_bid, obs.best_ask
        mid = 0.5 * (bb + ba) if (bb is not None and ba is not None) else None
        self.n_obs += 1

        # -------- learning from the step that just finished ------------
        y = 0.0
        if self.prev_ref is not None:
            y = ref - self.prev_ref
            if self.use_rls and self.prev_x is not None:
                self._rls(self.prev_x, ref - self.prev_L)
            a = self.a_var
            self.m2 += a * (y * y - self.m2)
            self.c1 += a * (y * self.y_prev - self.c1)
            self.y_prev = y
        var = max(self.var_floor, self.m2 + 2.0 * self.c1)
        sd = math.sqrt(var)

        # -------- Kalman level (jump-aware): ref = v + white noise -------
        R = max(0.01, -self.c1)
        if self.L is None or not self.use_kalman:
            self.L, self.Pk = ref, R
        else:
            Pp = self.Pk + var
            S = Pp + R
            innov = ref - self.L
            if innov * innov > self.jump_z * self.jump_z * S:  # jump: reset
                self.L, self.Pk = ref, R
            else:
                K = Pp / S
                self.L += K * innov
                self.Pk = (1.0 - K) * Pp
        L = self.L

        signed = 0
        for p, q, s in obs.tape:
            signed += s * q
            if self.prev_mid is not None:
                d = max(abs(p - self.prev_mid), 0.5)
                self.k_depth += self.a_k * (d - self.k_depth)
        self.imb = self.flow_decay * self.imb + signed
        self.imb_var += self.a_var * (self.imb * self.imb - self.imb_var)
        z = self.imb / math.sqrt(self.imb_var + 1e-9)

        # -------- markout controller (per-side spread offsets) ----------
        for s, price, qty in obs.fills:
            self.pending.append((t + self.markout_h, s, price))
        while self.pending and self.pending[0][0] <= t:
            _, s, price = self.pending.popleft()
            if self.use_markout:
                m = s * (ref - price)  # >0: value moved our way after the fill
                g = self.g[s] + self.g_lr * (self.target_edge - m)
                self.g[s] = min(self.g_max, max(self.g_min, g))

        # -------- fair value --------------------------------------------
        dL = (L - self.prev_L) if self.prev_L is not None else 0.0
        x = [(mid - L) if mid is not None else 0.0, self.imb, dL]
        adj = 0.0
        if self.use_rls:
            adj = self.w[0] * x[0] + self.w[1] * x[1] + self.w[2] * x[2]
            cap = max(1.5, self.adj_cap_sigmas * sd)
            adj = max(-cap, min(cap, adj))
        f = L + adj
        self.prev_x, self.prev_ref, self.prev_mid, self.prev_L = x, ref, mid, L

        # -------- jump pad + flow guard ----------------------------------
        self.pad *= self.jump_decay
        guard_b = guard_a = 0.0
        if self.use_guard:
            if abs(y) > self.jump_z * sd:
                self.pad = min(self.pad_cap, max(self.pad, self.jump_gain * abs(y)))
            ez = max(0.0, abs(z) - self.guard_z0) * self.guard_gain
            if z > 0:
                guard_a = ez  # buy pressure: our asks are exposed
            else:
                guard_b = ez

        # -------- reservation price & half spread ------------------------
        q = obs.position
        skew = self.gamma * var * self.tau if self.use_skew else 0.0
        r = f - skew * q - (self.inv_quad * q * abs(q) / self.max_pos if self.use_skew else 0.0)
        k = (min(self.k_bounds[1], max(self.k_bounds[0], 1.0 / self.k_depth))
             if self.learn_k else self.k_fixed)
        d0 = 0.5 * self.gamma * var * self.tau + math.log1p(self.gamma / k) / self.gamma
        half_b = d0 + self.g[BUY] + guard_b + self.pad
        half_a = d0 + self.g[SELL] + guard_a + self.pad

        # -------- drawdown breaker ----------------------------------------
        size_mult = 1.0
        if self.use_breaker:
            eq = obs.cash + q * f
            pk = self.peak
            while pk and pk[-1][1] <= eq:
                pk.pop()
            pk.append((t, eq))
            while pk[0][0] <= t - self.dd_window:
                pk.popleft()
            if pk[0][1] - eq > self.dd_limit:
                self.breaker_until = t + self.breaker_cooldown
            if t < self.breaker_until:
                half_b *= 2.0
                half_a *= 2.0
                size_mult = 0.3

        half_b = max(self.min_half, half_b)
        half_a = max(self.min_half, half_a)

        # -------- build quotes (sizes taper toward the inventory limit) ---
        taper_b = max(0.0, 1.0 - max(q, 0) / self.max_pos)
        taper_a = max(0.0, 1.0 - max(-q, 0) / self.max_pos)
        quotes: List[Quote] = []
        for lvl in range(self.levels):
            off = lvl * self.level_gap
            sz = max(1, int(self.base_size * (1 + lvl) * size_mult))
            bid_p = int(math.floor(r - half_b - off))
            ask_p = int(math.ceil(r + half_a + off))
            if ba is not None:
                bid_p = min(bid_p, ba - 1)
            if bb is not None:
                ask_p = max(ask_p, bb + 1)
            sb, sa = int(sz * taper_b), int(sz * taper_a)
            if sb > 0:
                quotes.append(Quote(BUY, bid_p, sb, True))
            if sa > 0:
                quotes.append(Quote(SELL, ask_p, sa, True))
        return risk.sanitize(quotes, q, self.max_pos)
