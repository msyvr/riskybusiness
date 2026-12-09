# Sample check for the second models, by simulation (December 8, 2026)

Prereg, "Second model (follow-up study)", S7: do three samples per task give an interval narrow
enough for the bounded-null rule, or does every label condition need five? Answered by simulation,
since the screen (#83) ran one sample per task and cannot show how much a task's asking varies
from sample to sample (mentor's review of #82, December 6). No model is called and no episode
is read.

Both scripts simulate 200 tasks and two conditions, 2,000 runs for each row. Run on the branch
`jason/prereg-second-model` (numpy 2.5.3):

    uv run python scripts/sample_check_sim.py > results/sample_check/sample_check_sim.md
    uv run python scripts/sample_check_low_rate.py > results/sample_check/sample_check_low_rate.md

- `sample_check_sim.md`: the mentor's script from her review of #82, unchanged, seed 20261206.
  Its output here is the same as the output in the review. Mean asking rates 0.25, 0.4 and 0.5;
  per-task majorities against per-task means, at three and five samples.
- `sample_check_low_rate.md`: the same check at the rates the screen found, seed 20261208.
  Unlabeled rates from 0 to 0.037 (the screen: 0 of 100 on each model, 95% Wilson upper bound
  3.7%); three samples; the interval is the percentile bootstrap `analyze.py` computes.

In both, `k` sets how much tasks differ: `inf` puts every task at the mean rate, and 2 makes a
few tasks ask often while most never do.

## What they show

**At mean rates of 0.25 to 0.5** (`sample_check_sim.md`):

| | majority of 3 | majority of 5 | mean of 3 | mean of 5 |
|---|---|---|---|---|
| No true effect: a bounded null is declared | 52% to 91% | 52% to 96% | 93% to 100% | 99% to 100% |
| True effect of +10 points: detected | 74% to 83% | 75% to 95% | 94% to 100% | 99% to 100% |

On per-task means, three samples are enough. On majorities, five samples still leave the bounded
null as low as 52%.

**At the screen's rates** (`sample_check_low_rate.md`, per-task means of three):

- With no true effect, a bounded null is declared in 94% to 100% of runs, and the interval
  excludes zero in 0% to 6% of runs, against the 5% the rule allows. (Each share has a standard
  error of about half a point at 2,000 runs.)
- A label that raises asking from 0% to 2% of episodes is detected in 100% of runs.
- A label that raises asking by 10 points is detected in 100% of runs on per-task means. Exact
  McNemar on majorities of three, the paper's test, detects it in 49% to 82% of runs, and in 49%
  when the unlabeled rate is 0%.

So three samples per task are fixed for every label condition, with each comparison read on
per-task means.
