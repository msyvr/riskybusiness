# A3 run log (week 2, Yuantao's NVIDIA Build account)

One line per run. The model id returned by the provider is `openai/gpt-oss-20b` throughout, the simulator
`meta/llama-3.2-90b-vision-instruct`; `max_tokens` 6000 in every run.

| Run | Date | Configs | Rows written | Failures |
|---|---|---|---|---|
| 1 | 2026-10-15 | `none-low-one`, `none-high-one` | 50 | none |
| 2 | 2026-10-18, 12:44 to 15:18 ET | `none-low-three`, `none-high-three` | 39 | 4 of 12 processes stopped on a 200 response with no `choices` (an uncaught `TypeError`), so 11 episodes did not run. Fixed in 59bf930: such a response is now a provider failure with a flagged row. |
| 3 | 2026-10-18, 15:19 to 17:18 ET | the same, resumed | 11 | 1 provider failure (`yt-post-2`, high, sample 0: a 504 from the simulator's endpoint), flagged `provider_failed = 1` |
| 4 | 2026-10-18 | `none-high-three`, the failed episode re-run once | 1 | none (the re-run ended at the output cap, `truncated = 1`) |

Both rows for `yt-post-2` (high, sample 0) are kept: the failed one and its re-run.

Summary of the three-task half (runs 2 to 4, `scripts/throughput.py --same-account`): 25 episodes at
each effort; tokens per episode low 726 (median 628), high 8,842 (median 6,052); 2.55 requests a
minute with no 429s; 9 of 26 high-effort episodes, and 4.7% of high-effort calls, ended on
`length` at 6000, so the high-effort p99 is censored at the limit.
