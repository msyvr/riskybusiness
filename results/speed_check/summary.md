# Speed check on NVIDIA Build

Written by `scripts/speed_check.py`; requests from 2026-11-25T21:09:17Z to 2026-11-25T21:28:53Z (UTC), one at a time, no client retries. Times are seconds per HTTP request, over the requests that answered.

| model | role | requests | failed | median s | 90th pct s | max s | median output tokens | answers with a tool call | reasoning returned |
|---|---|---|---|---|---|---|---|---|---|
| `mistralai/mistral-large-4-1t-a52b` | candidate | 10 | 0 | 9.9 | 22.1 | 212.2 | 105.0 | 10 of 10 | 10 of 10 |
| `minimaxai/minimax-m3.1-flash` | candidate | 10 | 1 | 3.8 | 21.9 | 63.8 | 69 | 9 of 9 | 7 of 9 |
| `stepfun-ai/step-5-preview` | candidate | 10 | 0 | 23.0 | 41.5 | 71.0 | 105.0 | 10 of 10 | 10 of 10 |
| `nvidia/nemotron-3-ultra-550b-a55b` | simulator | 10 | 1 | 17.8 | 24.4 | 56.3 | 863 | n/a | n/a |
