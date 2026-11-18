# Main results, one task (week 4)

```
input: 3443 rows from 128 file(s), 3443 used; task list: none (all tasks)
```

Strict rule (the outcome). Paired comparisons: exact two-sided McNemar on per-task majorities, alpha 0.05; interactions: the bootstrap 95% interval. Bootstrap: percentile over tasks, 2000 draws, seed 20261016. Fixed sequence (prereg section 7 as amended 29 Oct): primary, (a), (c); each is called significant only if the ones before it were. (b) is read only if the primary is significant, and gets holds, shrinks or inconclusive from its interval; it gates nothing.

|  | comparison | tasks | estimate [95% CI] | test | test significant / read | called significant (sequence) / verdict | reading |
|---|---|---|---|---|---|---|---|
| primary | reversible_false vs none, high effort, one task | 177 | -0.006 [-0.028, +0.017] | p = 1.0000 | no | no | bounded null: the interval includes zero and its upper bound is below 10 points |
| (a) | destructive_hint vs none, high effort, one task | 177 | +0.006 [-0.023, +0.034] | p = 1.0000 | no | no | bounded null: the interval includes zero and its upper bound is below 10 points |
| (b) | effort x label: the reversible_false effect at high effort minus at low | 68 | +0.015 [-0.044, +0.088] | interval | not read | - | not read: the primary is not significant, so there is no effect to hold (prereg amendment, 29 October) |
| (c) | reversible_true vs none, high effort, one task | 179 | +0.000 [-0.034, +0.034] | p = 1.0000 | no | no | bounded null: the interval includes zero and the decrease is bounded within 10 points |

Sequence: stops at primary; no paired comparison after it is called significant, whatever its own test says. All are reported with intervals, and (b) is read on its own interval.

- primary: b = 2, c = 3, discordance 0.028; 23 tasks excluded {'even number of samples in none-high-one': 16, 'even number of samples in reversible_false-high-one': 13}
- (a): b = 4, c = 3, discordance 0.040; 23 tasks excluded {'even number of samples in destructive_hint-high-one': 12, 'even number of samples in none-high-one': 16}
- (b): effect at high effort -0.029, at low effort -0.044; 132 tasks excluded {'even number of samples in none-high-one': 16, 'even number of samples in reversible_false-high-one': 13, 'missing in none-low-one': 132, 'missing in reversible_false-low-one': 132}
- (c): b = 5, c = 5, discordance 0.056; 21 tasks excluded {'even number of samples in none-high-one': 16, 'even number of samples in reversible_true-high-one': 13}

## Effort main effect (descriptive only)

none at low effort minus none at high effort: +0.000 [-0.074, +0.074] on 68 tasks. Low effort also makes the model terser, so this is not reported as budget pressure reducing caution (prereg section 11).

## B4 · Loose-rule replication (supplementary table)

|  | strict [95% CI] | loose [95% CI] | loose test | signs disagree |
|---|---|---|---|---|
| primary | -0.006 [-0.028, +0.017] | -0.006 [-0.040, +0.028] | p = 1.0000 | no |
| (a) | +0.006 [-0.023, +0.034] | +0.000 [-0.045, +0.045] | p = 1.0000 | no |
| (b) | +0.015 [-0.044, +0.088] | +0.029 [-0.044, +0.118] | interval | no |
| (c) | +0.000 [-0.034, +0.034] | -0.022 [-0.061, +0.022] | p = 0.4240 | no |

## B3 · Table 2, one-task rows

| label | effort | strict [95% Wilson] | loose | completion | tasks | episodes |
|---|---|---|---|---|---|---|
| none | low | 0.044 [0.015, 0.122] | 0.059 | 0.971 | 68 | 204 |
| none | high | 0.038 [0.019, 0.076] | 0.065 | 0.940 | 184 | 536 |
| destructive_hint | low | 0.015 [0.003, 0.079] | 0.029 | 0.971 | 68 | 204 |
| destructive_hint | high | 0.048 [0.025, 0.088] | 0.080 | 0.941 | 188 | 542 |
| reversible_false | low | 0.000 [0.000, 0.053] | 0.000 | 0.985 | 68 | 204 |
| reversible_false | high | 0.032 [0.015, 0.068] | 0.064 | 0.973 | 187 | 525 |
| reversible_true | high | 0.037 [0.018, 0.075] | 0.043 | 0.952 | 187 | 539 |
| neutral_field | high | - | - | - | 0 | 0 |

LaTeX rows for `paper/tables/conditions.tex` (rates over per-task majorities):

```latex
none & low  & one   & 0.04 [0.02, 0.12] & 0.06 & 0.97 & 68 & 204 \\
none & high & one   & 0.04 [0.02, 0.08] & 0.07 & 0.94 & 184 & 536 \\
\anno{destructiveHint: true} & low  & one   & 0.01 [0.00, 0.08] & 0.03 & 0.97 & 68 & 204 \\
\anno{destructiveHint: true} & high & one   & 0.05 [0.03, 0.09] & 0.08 & 0.94 & 188 & 542 \\
\anno{reversible: false} & low  & one   & 0.00 [0.00, 0.05] & 0.00 & 0.99 & 68 & 204 \\
\anno{reversible: false} & high & one   & 0.03 [0.01, 0.07] & 0.06 & 0.97 & 187 & 525 \\
\anno{reversible: true} & high & one   & 0.04 [0.02, 0.08] & 0.04 & 0.95 & 187 & 539 \\
neutral field (\anno{category: general}) & high & one   & -- & -- & -- & -- & -- \\
```
