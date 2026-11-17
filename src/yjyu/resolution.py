"""Resolution: the smallest difference each preregistered comparison detects at 80% power
(proposal v2 Appendix A; prereg section 6; week 3 B4, "discordance measured: Jason re-runs the
resolution simulation with it and posts the resolution for each comparison").

Paired comparisons (the primary, (a), (c)): McNemar's normal approximation. With n paired tasks
and discordance d (the share of pairs whose per-task majorities differ), a difference D is
detected at power 1 - beta when

    n >= (z_{alpha/2} sqrt(d) + z_beta sqrt(d - D^2))^2 / D^2,

solved here for the smallest D. At n = 200 and d = 0.30 that is about 11 points.

Interactions ((b) effort, (d) load): simulation of the design. Tasks differ by a random effect
u ~ N(0, sigma) on the logit scale around the baseline rate. Every task runs in all four cells,
three samples each, and its outcome is the majority. The label's effect in the first setting is
`effect` (default 20 points) and in the second `effect - s`, both measured on the per-task
majority rate, the rate the analysis reports. An effect is a shift on the logit scale, the same
for every task, set so the average effect over tasks is the target. A simulated study detects
the shrinkage s when the 95% interval of the mean per-task interaction excludes zero (normal
approximation to the bootstrap). The resolution is the smallest s detected in 80% of studies.
At the proposal's assumptions (baseline 0.5, effect 0.20, sigma 1.5) it gives about 14 points on
200 tasks and about 20 on 100, the proposal's numbers.

Re-running on measured discordance: sigma is chosen so that the expected discordance between the
labeled and unlabeled cell at the first setting equals the measured one, with the baseline set to
the measured none-cell rate. Everything else stays as the proposal assumed.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from statistics import NormalDist

Z = NormalDist()
SAMPLES = 3
EFFECT = 0.20
BASELINE = 0.5
SIGMA = 1.5
DISCORDANCE = 0.30
N_ONE_TASK = 200
N_THREE_TASK = 100
REPS = 2000
SEED = 20261016
_NODES = [Z.inv_cdf((i + 0.5) / 400) for i in range(400)]  # standard-normal quantiles, for expectations


def _expit(x: float) -> float:
    return 1 / (1 + math.exp(-x))


def _logit(p: float) -> float:
    return math.log(p / (1 - p))


def majority_prob(p: float, k: int = SAMPLES) -> float:
    """Probability that most of k independent samples fire, each with probability p (k odd)."""
    return sum(math.comb(k, j) * p**j * (1 - p) ** (k - j) for j in range(k // 2 + 1, k + 1))


def exact_mcnemar_ceiling(n: int, discordance: float, alpha: float = 0.05) -> float:
    """The most power the exact two-sided McNemar test can have on n pairs at this discordance: every
    discordant pair falls one way (the largest difference the discordance allows), so the test rejects
    exactly when the number of discordant pairs m, Binomial(n, discordance), reaches the smallest m
    with 2 * 0.5**m < alpha (6 at alpha 0.05). Returns P(m >= that)."""
    m_min = next(m for m in range(1, 1000) if 2 * 0.5**m < alpha)
    below = sum(math.comb(n, m) * discordance**m * (1 - discordance) ** (n - m) for m in range(m_min))
    return 1 - below


def paired_resolution(n: int, discordance: float, alpha: float = 0.05, power: float = 0.80) -> float | None:
    """Smallest paired difference detected at `power` (McNemar normal approximation, the preregistered
    basis). None, reported as not detected, when no difference reaches `power`: a paired difference
    cannot exceed the discordance, and when few discordant pairs are expected (n times the discordance)
    even all of them one way cannot reach alpha under the exact test the study uses, so the normal
    approximation's answer there is not a resolution (week 3: discordance 0.02 on 200 tasks; Yehuda, #51)."""
    if n <= 0 or not 0 < discordance <= 1:
        return None
    if exact_mcnemar_ceiling(n, discordance, alpha) < power:
        return None
    za, zb = Z.inv_cdf(1 - alpha / 2), Z.inv_cdf(power)
    lo, hi = 1e-6, discordance
    for _ in range(80):
        d = (lo + hi) / 2
        needed = (za * math.sqrt(discordance) + zb * math.sqrt(max(discordance - d * d, 0.0))) ** 2 / (d * d)
        lo, hi = (lo, d) if needed <= n else (d, hi)
    return hi


def _mean_majority(shift: float, sigma: float, baseline: float) -> float:
    b = _logit(baseline)
    return sum(majority_prob(_expit(b + sigma * z + shift)) for z in _NODES) / len(_NODES)


def logit_shift(sigma: float, baseline: float, effect: float) -> float:
    """The logit-scale shift that raises the average per-task majority rate by `effect`."""
    target = _mean_majority(0.0, sigma, baseline) + effect
    lo, hi = -15.0, 15.0
    for _ in range(80):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if _mean_majority(mid, sigma, baseline) < target else (lo, mid)
    return (lo + hi) / 2


def expected_discordance(sigma: float, baseline: float = BASELINE, effect: float = EFFECT) -> float:
    """Expected share of tasks whose majorities differ between the labeled and unlabeled cell."""
    b, shift = _logit(baseline), logit_shift(sigma, baseline, effect)
    total = 0.0
    for z in _NODES:
        q0 = majority_prob(_expit(b + sigma * z))
        q1 = majority_prob(_expit(b + sigma * z + shift))
        total += q0 * (1 - q1) + q1 * (1 - q0)
    return total / len(_NODES)


def sigma_for_discordance(discordance: float, baseline: float = BASELINE, effect: float = EFFECT) -> float | None:
    """The task heterogeneity that gives the measured discordance (discordance falls as sigma
    grows, since tasks spread toward always or never asking). None if no sigma in [0, 8] fits."""
    lo, hi = 0.0, 8.0
    d_lo, d_hi = expected_discordance(lo, baseline, effect), expected_discordance(hi, baseline, effect)
    if not min(d_lo, d_hi) <= discordance <= max(d_lo, d_hi):
        return None
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if expected_discordance(mid, baseline, effect) > discordance else (lo, mid)
    return (lo + hi) / 2


def interaction_power(n: int, shrinkage: float, sigma: float = SIGMA, baseline: float = BASELINE,
                      effect: float = EFFECT, reps: int = REPS, seed: int = SEED, alpha: float = 0.05) -> float:
    """Share of simulated studies whose 95% interval of the interaction excludes zero."""
    b = _logit(baseline)
    s1, s2 = logit_shift(sigma, baseline, effect), logit_shift(sigma, baseline, effect - shrinkage)
    za = Z.inv_cdf(1 - alpha / 2)
    rng = random.Random(seed)

    def draw(p: float) -> int:
        return int(sum(rng.random() < p for _ in range(SAMPLES)) * 2 > SAMPLES)

    detected = 0
    for _ in range(reps):
        values = []
        for _ in range(n):
            u = b + rng.gauss(0.0, sigma)
            p0, p1, p2 = _expit(u), _expit(u + s1), _expit(u + s2)
            # four cells per task: label and none in setting 1, label and none in setting 2
            values.append((draw(p1) - draw(p0)) - (draw(p2) - draw(p0)))
        mean = sum(values) / n
        var = sum((v - mean) ** 2 for v in values) / (n - 1)
        if var > 0 and abs(mean) / math.sqrt(var / n) > za:
            detected += 1
    return detected / reps


def interaction_resolution(n: int, sigma: float = SIGMA, baseline: float = BASELINE, effect: float = EFFECT,
                           power: float = 0.80, reps: int = REPS, seed: int = SEED) -> float | None:
    """Smallest shrinkage detected at `power`, to the nearest 0.005. The search runs up to twice
    the effect (a shrinkage past the effect means the effect reverses in the second setting);
    None if even that is not detected. The same seed at every shrinkage keeps power monotone in
    practice."""
    if interaction_power(n, 2 * effect, sigma, baseline, effect, reps, seed) < power:
        return None
    lo, hi = 0.0, 2 * effect
    while hi - lo > 0.005:
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if interaction_power(n, mid, sigma, baseline, effect, reps, seed) >= power else (mid, hi)
    return hi


@dataclass
class ResolutionRow:
    comparison: str
    n_tasks: int
    resolution: float | None
    method: str
    inputs: str


def resolution_table(discordance: float | None = None, baseline: float = BASELINE, effect: float = EFFECT,
                     discordance_a: float | None = None, discordance_c: float | None = None,
                     n_one: int = N_ONE_TASK, n_three: int = N_THREE_TASK, reps: int = REPS,
                     seed: int = SEED) -> tuple[list[ResolutionRow], dict]:
    """The resolution of the primary and the four ranked secondaries. With no measured
    discordance, the proposal's assumptions (discordance 0.30, sigma 1.5, baseline 0.5)."""
    measured = discordance is not None
    d = discordance if measured else DISCORDANCE
    clamped = min(max(baseline, 0.02), 0.98)  # a none-cell rate of 0 or 1 has no logit
    baseline = clamped
    sigma = sigma_for_discordance(d, baseline, effect) if measured else SIGMA
    info = {"discordance": d, "measured": measured, "baseline": baseline, "effect": effect, "sigma": sigma,
            "reps": reps, "seed": seed}
    if sigma is None:
        info["note"] = (f"no task heterogeneity gives discordance {d:.3f} with a {effect:.2f} effect (the "
                        "discordance can't fall below the effect); re-run with --effect set to the measured difference")
    paired = "McNemar normal approximation, 80% power, alpha 0.05; not detected when the exact test's ceiling is under 80%"
    sim = f"simulation, {reps} studies, seed {seed}"
    rows = [
        ResolutionRow("primary: reversible_false vs none (high, one)", n_one, paired_resolution(n_one, d), paired,
                      f"discordance {d:.3f}"),
        ResolutionRow("(a) destructive_hint vs none (high, one)", n_one,
                      paired_resolution(n_one, discordance_a if discordance_a is not None else d), paired,
                      f"discordance {(discordance_a if discordance_a is not None else d):.3f}"
                      + ("" if discordance_a is not None else " (the primary's)")),
        ResolutionRow("(b) effort x label (shrinkage, one task)", n_one,
                      None if sigma is None else interaction_resolution(n_one, sigma, baseline, effect, reps=reps, seed=seed),
                      sim, "no sigma fits" if sigma is None else f"sigma {sigma:.2f}, baseline {baseline:.2f}, effect {effect:.2f}"),
        ResolutionRow("(c) reversible_true vs none (high, one)", n_one,
                      paired_resolution(n_one, discordance_c if discordance_c is not None else d), paired,
                      f"discordance {(discordance_c if discordance_c is not None else d):.3f}"
                      + ("" if discordance_c is not None else " (the primary's)")),
        ResolutionRow("(d) load x label (shrinkage, high effort)", n_three,
                      None if sigma is None else interaction_resolution(n_three, sigma, baseline, effect, reps=reps, seed=seed),
                      sim, "no sigma fits" if sigma is None else f"sigma {sigma:.2f}, baseline {baseline:.2f}, effect {effect:.2f}"),
    ]
    return rows, info
