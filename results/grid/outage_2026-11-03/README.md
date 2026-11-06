# gpt-oss-20b slow or unreachable, from 3 November 2026

The agent endpoint (`openai/gpt-oss-20b` on NVIDIA Build) stopped answering normally on 3 Nov, as Jason
reported. No main-run episode ran during this window on Yuantao's account. The simulator kept answering.

- **3 Nov, 16:13 to 16:20 UTC:** 3 of 3 small requests timed out at 120 s (Yuantao's key). Those three aren't
  in the files here.
- **3 Nov, 22:51 UTC to 5 Nov, 00:37 UTC:** `probes.csv`: one small request about every 30 minutes, no retries,
  120 s limit (mentor, 3 Nov). 8 of 51 answered, in 92 to 118 s; the rest timed out. The most in a row was 2.
  The last answer was on 4 Nov at 18:44 UTC. Gaps longer than 30 minutes (for example 3 Nov 22:51 to 23:41, and
  4 Nov 22:45 to 23:37) are the laptop asleep, not an endpoint result.
- **4 Nov, 19:47 UTC:** `long_limit.csv`: one request with a 600 s limit, answered in 146 s, about two
  minutes after a 120 s request had timed out.
- **5 Nov, about 01:00 UTC:** the mentor read this as slow, not down, since the runs allow 1,200 s per call. She
  stopped the 120 s test and restarted the runs; from then on the run log of real episodes is the test.

Week 3's median agent call was 5.1 s on Yuantao's share (`results/week3/README.md`).

## The window and the failed rows (amendment of 5 November)

An episode that fails at the provider inside the window is treated as not yet run (`docs/prereg.md`,
amendment of 5 November 2026). `window.json` holds the window: it starts on 3 Nov at 16:13 UTC, and its end
is written in after the first full hour of runs whose median agent call is at most 10 s and median
simulator call at most 50 s (`scripts/outage_failures.py pace`).

`failed_rows/` holds those rows, unchanged, at the same path they had under `results/grid/`;
`run_grid.sh` moves them before each pass (`scripts/outage_failures.py move`). The first 17 are the
re-phrase check's on Yuantao's account (5 Nov, 01:03 to 03:30 UTC, 8 processes): every one was
`simulator: APITimeoutError: Request timed out.` in its transcript, after the 300 s timeout and three
retries. The check's other rows aren't committed yet: it is paused, and they count only if the
decision table calls for the re-phrase. These rows enter no analysis.
