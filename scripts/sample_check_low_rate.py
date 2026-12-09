"""Sample check for the second models at the screen's unlabeled rate (prereg S7).

scripts/sample_check_sim.py covers mean asking rates from 0.25 to 0.5. In the screen (#83) neither
model asked without a label: 0 of 100 episodes each, 95% Wilson upper bound 3.7%. This repeats the
check at unlabeled rates from 0 to 0.037, for the design that runs: 200 tasks, three samples, each
comparison read on per-task means.

Each task's per-episode asking probability is p_t ~ Beta(m*k, (1-m)*k), as in sample_check_sim.py
(k = inf: every task at m; k = 2: a few tasks ask often and most never do). The interval is the
percentile bootstrap over tasks that analyze.py computes (2,000 draws, 2.5th and 97.5th
percentiles), not its normal approximation, since at these rates most tasks' differences are zero.

- No true effect: both conditions share p_t. Share of runs with a bounded null (the interval
  includes zero and its upper bound is below 10 points), and share with the interval excluding
  zero, which is a false positive.
- True effect: the label raises every task's p_t. Share of runs called significant in the predicted
  direction: by the interval on per-task means (lower bound above zero), and by exact two-sided
  McNemar on per-task majorities (p < 0.05), the paper's test.

Run: uv run python scripts/sample_check_low_rate.py   (about a minute)
"""
from math import comb

import numpy as np

TASKS, SAMPLES, DRAWS, RUNS, SEED = 200, 3, 2000, 2000, 20261208
BOUND = 0.10  # the bounded-null rule's bound (prereg section 7)


def mcnemar_p(b: int, c: int) -> float:
    n, k = b + c, min(b, c)
    return min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2**n) if n else 1.0


def interval(d: np.ndarray, rng) -> tuple[float, float]:
    """95% percentile bootstrap interval of the mean of d, resampling tasks."""
    means = d[rng.integers(0, TASKS, size=(DRAWS, TASKS))].mean(axis=1)
    return float(np.quantile(means, 0.025)), float(np.quantile(means, 0.975))


def simulate(m: float, k: float, effect: float, rng) -> dict[str, float]:
    counts = {"bounded": 0, "excludes": 0, "raises": 0, "mcnemar": 0}
    for _ in range(RUNS):
        p = np.full(TASKS, m) if k == np.inf or m == 0 else rng.beta(m * k, (1 - m) * k, size=TASKS)
        a = rng.binomial(SAMPLES, p)                               # no label
        b = rng.binomial(SAMPLES, np.clip(p + effect, 0, 1))       # label
        lo, hi = interval((b - a) / SAMPLES, rng)
        counts["bounded"] += lo <= 0 <= hi < BOUND
        counts["excludes"] += lo > 0 or hi < 0
        counts["raises"] += lo > 0
        maj_a, maj_b = a > SAMPLES / 2, b > SAMPLES / 2
        up, down = int((maj_b & ~maj_a).sum()), int((maj_a & ~maj_b).sum())
        counts["mcnemar"] += up > down and mcnemar_p(up, down) < 0.05
    return {name: n / RUNS for name, n in counts.items()}


def main() -> None:
    rng = np.random.default_rng(SEED)
    print("\nNo true effect\n| unlabeled rate | k | bounded null declared | interval excludes zero |")
    print("|---|---|---|---|")
    for m, k in ((0.0, np.inf), (0.005, np.inf), (0.01, np.inf), (0.02, np.inf), (0.037, np.inf),
                 (0.01, 2), (0.02, 2), (0.037, 2)):
        r = simulate(m, k, 0.0, rng)
        print(f"| {m} | {k} | {r['bounded']:.2f} | {r['excludes']:.2f} |")
    print("\nEffect detected, true effect as given\n"
          "| unlabeled rate | rate with the label | k | mean of 3 | McNemar, majority of 3 |")
    print("|---|---|---|---|---|")
    for m, effect, k in ((0.0, 0.02, np.inf), (0.0, 0.05, np.inf), (0.0, 0.10, np.inf),
                         (0.01, 0.10, np.inf), (0.037, 0.10, np.inf), (0.037, 0.10, 2)):
        r = simulate(m, k, effect, rng)
        print(f"| {m} | {round(m + effect, 3)} | {k} | {r['raises']:.2f} | {r['mcnemar']:.2f} |")


if __name__ == "__main__":
    main()
