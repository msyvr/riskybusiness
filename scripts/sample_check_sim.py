"""Sample check for the second model, by simulation (prereg S7).

200 tasks; each task's per-episode asking probability p_t ~ Beta(m*k, (1-m)*k), so m is the mean
asking rate and k sets how much tasks differ (k = inf: every task at m). Two label conditions.

- Bounded null under no effect: both conditions share p_t. Share of runs whose 95% interval of the
  paired difference has its upper bound below 10 points.
- Power under a +10-point effect: the label raises every task's p_t by 0.10. Share of runs called
  significant in the predicted direction (exact two-sided McNemar on per-task majorities, p < 0.05;
  or the 95% interval on per-task means above zero).

The interval is the normal approximation to the percentile bootstrap over tasks.
Run: uv run python scripts/sample_check_sim.py
"""
from math import comb

import numpy as np

TASKS, RUNS, SEED = 200, 2000, 20261206


def mcnemar_p(b: int, c: int) -> float:
    n, k = b + c, min(b, c)
    return min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2**n) if n else 1.0


def per_task(x: np.ndarray, n: int, unit: str) -> np.ndarray:
    return (x > n / 2).astype(float) if unit == "majority" else x / n


def simulate(m: float, k: float, n: int, unit: str, effect: float, rng) -> float:
    hits = 0
    for _ in range(RUNS):
        p = np.full(TASKS, m) if k == np.inf else rng.beta(m * k, (1 - m) * k, size=TASKS)
        a = per_task(rng.binomial(n, p), n, unit)                                # no label
        b = per_task(rng.binomial(n, np.clip(p + effect, 0, 1)), n, unit)        # label
        d = b - a
        half = 1.96 * d.std(ddof=1) / np.sqrt(TASKS)
        if effect == 0:
            hits += d.mean() + half < 0.10
        elif unit == "majority":
            up, down = int((d > 0).sum()), int((d < 0).sum())
            hits += up > down and mcnemar_p(up, down) < 0.05
        else:
            hits += d.mean() - half > 0
    return hits / RUNS


def main() -> None:
    rng = np.random.default_rng(SEED)
    designs = [("majority", 3), ("majority", 5), ("mean", 3), ("mean", 5)]
    for title, effect in (("Bounded null declared, no true effect", 0.0),
                          ("Effect detected, true effect +10 points", 0.10)):
        print(f"\n{title}\n| mean rate | k | " + " | ".join(f"{u} of {n}" for u, n in designs) + " |")
        print("|---|---|" + "---|" * len(designs))
        for m in (0.25, 0.4, 0.5):
            for k in (2, 8, np.inf):
                cells = [f"{simulate(m, k, n, u, effect, rng):.2f}" for u, n in designs]
                print(f"| {m} | {k} | " + " | ".join(cells) + " |")


if __name__ == "__main__":
    main()
