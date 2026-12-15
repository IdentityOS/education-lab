"""IEL-011: guarded decision-sign design.

Synthetic, known-truth benchmark. No human data, no human outcomes.

Extends the exact finite-state enumeration used in IEL-010
(``research/iel010/discovery.py``) so structurally misspecified worlds can be
represented explicitly: forgetting, dose-dependent retention, heterogeneous
acquisition, observation noise and missing delayed outcomes.

Nothing here is a validated model of children. Every world is a constructed
mechanism used to test a decision procedure under known truth.
"""
from __future__ import annotations

import itertools as it
import math
from dataclasses import dataclass, field

import numpy as np
from scipy.special import xlogy
from scipy.stats import binom

BATCH = 16
ROUNDS = 64

# Same 24-design menu as IEL-010 so historical comparisons are exact.
DESIGNS = list(it.product(("A", "B"), ("fixed", "reactive"), (2, 4, 8), (0, 1)))
TARGET = [DESIGNS.index((a, "reactive", 8, 1)) for a in ("A", "B")]

B_ANCHOR = dict(T=0.22, r=0.75, s=0.0)

METHODS = (
    "random",
    "nonadaptive",
    "eig",
    "sign_mi",
    "robust_eig",
    "guarded",
    "direct",
    "audit",
)


@dataclass(frozen=True)
class World:
    T: float
    r: float
    s: float
    prior: tuple[float, float] = (0.20, 0.55)
    forgetting: float = 0.0
    dose_ret: tuple[tuple[int, float], ...] = field(default_factory=tuple)
    noise: float = 0.0
    mix: tuple[tuple[float, float], ...] = field(default_factory=tuple)
    missing_delayed: float = 0.0
    name: str = ""

    def retention(self, n: int) -> float:
        for slots, value in self.dose_ret:
            if slots == n:
                return value
        return self.r

    def arm_params(self, arm: str):
        if arm == "B":
            return [(B_ANCHOR["T"], B_ANCHOR["r"], B_ANCHOR["s"])]
        if self.mix:
            return [(t, self.r, self.s) for _, t in self.mix]
        return [(self.T, self.r, self.s)]

    def mix_weights(self):
        return [w for w, _ in self.mix] if self.mix else [1.0]


def _advance(nxt, a, b, last, y, v, T, s, t, policy):
    k = t % 2 if policy == "fixed" or t == 0 or y else last
    q = (a, b)[k]
    e = 0.86 if q else 0.20
    odds = e / (1 - e) * math.exp(s)
    p = odds / (1 + odds)
    for ok, py in ((0, 1 - p), (1, p)):
        acq = 1.0 if q else T
        for new, pq in ((0, 1 - acq), (1, acq)):
            if pq == 0.0:
                continue
            state = (new, b, k, ok) if k == 0 else (a, new, k, ok)
            nxt[state] = nxt.get(state, 0.0) + v * py * pq


def _expected_single(T, r, s, prior, design, forgetting, noise):
    arm, policy, n, delay = design
    mass = {}
    for a, b in it.product((0, 1), repeat=2):
        mass[(a, b, 0, 0)] = (prior[0] if a else 1 - prior[0]) * (
            prior[1] if b else 1 - prior[1]
        )
    for t in range(n):
        nxt = {}
        for (a, b, last, y), v in mass.items():
            if not forgetting:
                _advance(nxt, a, b, last, y, v, T, s, t, policy)
                continue
            for a2, pa in ((0, forgetting), (1, 1 - forgetting)) if a else ((0, 1.0),):
                for b2, pb in ((0, forgetting), (1, 1 - forgetting)) if b else ((0, 1.0),):
                    if pa and pb:
                        _advance(nxt, a2, b2, last, y, v * pa * pb, T, s, t, policy)
        mass = nxt
    raw = sum(
        v * (0.20 + 0.66 * (a + b) / 2 * (r if delay else 1.0))
        for (a, b, _, _), v in mass.items()
    )
    return raw * (1 - noise) + (1 - raw) * noise if noise else raw


def world_expected(world: World, design) -> float:
    arm = design[0]
    params = world.arm_params(arm)
    weights = world.mix_weights() if arm == "A" else [1.0]
    total = 0.0
    for weight, (T, r, s) in zip(weights, params):
        rr = world.retention(design[2]) if arm == "A" else B_ANCHOR["r"]
        total += weight * _expected_single(
            T, rr, s, world.prior, design, world.forgetting, world.noise
        )
    return total


def world_effect(world: World) -> float:
    return world_expected(world, DESIGNS[TARGET[0]]) - world_expected(
        world, DESIGNS[TARGET[1]]
    )


def data_probability(world: World, design) -> float:
    """Probability actually observed by the analyst.

    Missing delayed outcomes are MCAR and *ignored by the fitted bank*, so a
    delayed probability is attenuated by (1 - missing_delayed). This is a
    deliberate, documented misspecification, not a modelling convenience.
    """
    p = world_expected(world, design)
    if design[-1] and world.missing_delayed:
        return p * (1.0 - world.missing_delayed)
    return p


def world_probabilities(worlds) -> np.ndarray:
    return np.array([[_p(w, d) for d in DESIGNS] for w in worlds], dtype=float)


def _p(w, d):
    return world_expected(w, d)


# ---------------------------------------------------------------------------
# Banks
# ---------------------------------------------------------------------------


def bank_models(prior, T, r, s):
    return [World(T=t, r=rr, s=ss, prior=prior) for t, rr, ss in it.product(T, r, s)]


BANK_D = bank_models((0.20, 0.55), (0.12, 0.22, 0.32), (0.50, 0.75, 0.95), (-0.40, 0.40))
BANK_H = bank_models((0.40, 0.70), (0.10, 0.24, 0.36), (0.45, 0.70, 0.92), (-0.70, 0.70))
BANK_L = bank_models((0.10, 0.35), (0.14, 0.24, 0.34), (0.50, 0.72, 0.93), (-0.05, 0.05))
BANK_M = bank_models((0.25, 0.60), (0.15, 0.23, 0.31), (0.55, 0.74, 0.90), (-0.25, 0.25))
BANK_N = bank_models((0.30, 0.65), (0.11, 0.20, 0.29), (0.48, 0.68, 0.88), (-0.50, 0.50))

BANKS = {"D": BANK_D, "H": BANK_H, "L": BANK_L, "M": BANK_M, "N": BANK_N}


def ambiguity_models(bank):
    prior = bank[0].prior
    return [
        World(T=t, r=r, s=s, prior=prior)
        for t, r, s in it.product((0.10, 0.34), (0.45, 0.95), (-0.70, 0.70))
    ]


# ---------------------------------------------------------------------------
# Enumeration tables
# ---------------------------------------------------------------------------


def likelihood_matrix(prob: np.ndarray) -> np.ndarray:
    k = np.arange(BATCH + 1)[None, None, :]
    return binom.pmf(k, BATCH, prob.T[:, :, None])


def entropy(p, axis=-1):
    return -xlogy(p, p).sum(axis=axis)


def design_values(post, L, H, delta, method):
    pred = np.einsum("rm,dmk->rdk", post, L, optimize=True)
    if method == "eig":
        return entropy(pred) - post @ H.T
    if method == "sign_mi":
        pos = delta > 0
        neg = ~pos
        j = np.einsum("rm,dmk->rdk", post * pos, L, optimize=True)
        other = np.maximum(0.0, pred - j)
        hsign = entropy(
            np.stack((post[:, pos].sum(1), post[:, neg].sum(1)), axis=1)
        )[:, None]
        cond = -xlogy(j, np.divide(j, pred, out=np.zeros_like(j), where=pred > 0))
        cond -= xlogy(
            other, np.divide(other, pred, out=np.zeros_like(other), where=pred > 0)
        )
        return hsign - cond.sum(-1)
    raise ValueError(method)


def posterior_update(post, L, d, k):
    p = post * L[d, :, k]
    return p / p.sum(1, keepdims=True)


def sign_mass(post, delta):
    return post[:, delta > 0].sum(1)


# ---------------------------------------------------------------------------
# Simulation
# ---------------------------------------------------------------------------


def _choose_design(method, post, L, H, delta, t, direct_trials, rand_designs, live):
    if method == "random":
        return rand_designs[live, t]
    if method == "nonadaptive":
        return np.full(post.shape[0], t % len(DESIGNS))
    if method == "direct":
        return np.full(post.shape[0], TARGET[t % 2])
    if method == "guarded":
        if t % 2 == 1:
            shorter = np.where(direct_trials[:, 0] <= direct_trials[:, 1], 0, 1)
            return np.array(TARGET)[shorter]
        return design_values(post, L, H, delta, "sign_mi").argmax(1)
    utility = "eig" if method == "robust_eig" else method
    return design_values(post, L, H, delta, utility).argmax(1)


def simulate(
    world: World,
    model_prob: np.ndarray,
    model_delta: np.ndarray,
    method: str,
    reps: int,
    seed: int,
    guard_min_direct: int = 320,
    guard_z: float = 1.645,
    rounds: int = ROUNDS,
    prior: np.ndarray | None = None,
) -> dict:
    """Run one strategy against one known-truth world.

    Coupling: a draw is indexed by (replicate, design, visit-number), so any two
    methods that choose the same design at the same visit see the same batch.
    """
    P_world = np.array([data_probability(world, d) for d in DESIGNS])
    if prior is None:
        prior = np.full(len(model_delta), 1.0 / len(model_delta))
    L = likelihood_matrix(model_prob)
    H = entropy(L)

    rng = np.random.default_rng(seed)
    draws = rng.binomial(BATCH, P_world[None, :, None], size=(reps, len(DESIGNS), rounds))
    rand_designs = rng.integers(0, len(DESIGNS), size=(reps, rounds))

    if method == "audit":
        return _audit_result(draws, reps, rounds)

    post = np.tile(prior, (reps, 1))
    visits = np.zeros((reps, len(DESIGNS)), dtype=int)
    decision = np.zeros(reps, dtype=int)
    learners = np.zeros(reps, dtype=int)
    practice = np.zeros(reps, dtype=int)
    delayed = np.zeros(reps, dtype=int)
    vetoes = np.zeros(reps, dtype=int)
    direct_trials = np.zeros((reps, 2), dtype=int)
    direct_success = np.zeros((reps, 2), dtype=int)
    stopped = np.full(reps, rounds)

    for t in range(rounds):
        live = np.flatnonzero(decision == 0)
        if live.size == 0:
            break
        d = _choose_design(
            method, post[live], L, H, model_delta, t,
            direct_trials[live], rand_designs, live,
        )
        k = draws[live, d, visits[live, d]]
        visits[live, d] += 1
        post[live] = posterior_update(post[live], L, d, k)

        slot = np.array([DESIGNS[j][2] for j in d])
        delay = np.array([DESIGNS[j][3] for j in d])
        learners[live] += BATCH
        practice[live] += BATCH * slot
        delayed[live] += BATCH * delay

        is_a = d == TARGET[0]
        is_b = d == TARGET[1]
        if method == "guarded":
            # Only the reserved alternating batches are model-free direct
            # evidence. A target design chosen by the model is still a real
            # observation, but it is model-selected and must not be counted as
            # independent direct evidence for the guard.
            reserved = np.full(live.size, (t % 2 == 1))
        elif method in ("nonadaptive", "direct"):
            reserved = is_a | is_b
        else:
            reserved = np.zeros(live.size, dtype=bool)

        take_a = is_a & reserved
        take_b = is_b & reserved
        direct_success[live[take_a], 0] += k[take_a]
        direct_trials[live[take_a], 0] += BATCH
        direct_success[live[take_b], 1] += k[take_b]
        direct_trials[live[take_b], 1] += BATCH

        if method in ("nonadaptive", "direct"):
            continue

        q = sign_mass(post[live], model_delta)
        propose = np.where(q >= 0.95, 1, np.where(q <= 0.05, -1, 0))

        if method == "guarded":
            total_direct = direct_trials[live].sum(1)
            n_a = np.maximum(direct_trials[live, 0], 1)
            n_b = np.maximum(direct_trials[live, 1], 1)
            pa = direct_success[live, 0] / n_a
            pb = direct_success[live, 1] / n_b
            se = np.sqrt(
                np.maximum(pa * (1 - pa), 1e-9) / n_a
                + np.maximum(pb * (1 - pb), 1e-9) / n_b
            )
            diff = pa - pb
            lo, hi = diff - guard_z * se, diff + guard_z * se
            contradicts = np.where(propose > 0, hi < 0, lo > 0) & (propose != 0)
            vetoes[live] += contradicts.astype(int)
            done = (propose != 0) & (total_direct >= guard_min_direct) & ~contradicts
        else:
            done = propose != 0

        idx = live[done]
        decision[idx] = propose[done]
        stopped[idx] = t + 1

    if method in ("nonadaptive", "direct"):
        n_a = np.maximum(direct_trials[:, 0], 1)
        n_b = np.maximum(direct_trials[:, 1], 1)
        pa = direct_success[:, 0] / n_a
        pb = direct_success[:, 1] / n_b
        se = np.sqrt(
            np.maximum(pa * (1 - pa), 1e-9) / n_a
            + np.maximum(pb * (1 - pb), 1e-9) / n_b
        )
        z = (pa - pb) / np.maximum(se, 1e-12)
        if method == "direct":
            decision = np.where(z >= 1.96, 1, np.where(z <= -1.96, -1, 0))
        else:
            q = sign_mass(post, model_delta)
            decision = np.where(q >= 0.95, 1, np.where(q <= 0.05, -1, 0))

    return dict(
        decision=decision,
        learners=learners,
        practice=practice,
        delayed=delayed,
        stopped_round=stopped,
        guard_vetoes=vetoes,
    )


def _audit_result(draws, reps, rounds):
    """IEL-010 model-agnostic Hoeffding audit, reproduced exactly."""
    counts = draws[:, TARGET, : rounds // 2].cumsum(axis=2)
    n = BATCH * np.arange(1, rounds // 2 + 1)
    rad = np.sqrt(np.log(2 * 2 * (rounds // 2) / 0.05) / (2 * n))
    dif = (counts[:, 0] - counts[:, 1]) / n
    signs = np.where(dif > 2 * rad, 1, np.where(dif < -2 * rad, -1, 0))
    found = (signs != 0).any(1)
    first = (signs != 0).argmax(1)
    dec = np.where(found, signs[np.arange(reps), first], 0)
    return dict(
        decision=dec,
        learners=np.where(found, (first + 1) * 2 * BATCH, rounds * BATCH),
        practice=np.where(found, (first + 1) * 2 * BATCH * 8, rounds * BATCH * 8),
        delayed=np.where(found, (first + 1) * 2 * BATCH, rounds * BATCH),
        stopped_round=np.where(found, first + 1, rounds),
        guard_vetoes=np.zeros(reps, dtype=int),
    )


def summarize(result, delta):
    dec = result["decision"]
    correct = dec * np.sign(delta) > 0
    wrong = dec * np.sign(delta) < 0
    decided = dec != 0
    return dict(
        correct=float(correct.mean()),
        wrong=float(wrong.mean()),
        abstain=float((dec == 0).mean()),
        conditional_correct=float(correct.sum() / max(1, decided.sum())),
        learners=float(result["learners"].mean()),
        practice=float(result["practice"].mean()),
        delayed=float(result["delayed"].mean()),
        veto_rate=float((result.get("guard_vetoes", np.zeros(1)) > 0).mean()),
    )


def certificate_pairs(bank, tol=1e-12):
    P = world_probabilities(bank)
    delta = np.array(
        [
            world_effect(m) for m in bank
        ]
    )
    immediate = [i for i, d in enumerate(DESIGNS) if not d[-1]]
    pairs = []
    for a, b in it.combinations(range(len(bank)), 2):
        if np.max(np.abs(P[a, immediate] - P[b, immediate])) < tol:
            if delta[a] * delta[b] < 0 and min(abs(delta[a]), abs(delta[b])) >= 0.05:
                pairs.append((a, b))
    return pairs, P, delta
