# The second-model screen: asking rates

Written by `scripts/screen_summary.py`.

| model | condition | episodes | scorable | strict asked | strict rate [95% Wilson] | loose asked | called as written | median episode min | failed tries | missing |
|---|---|---|---|---|---|---|---|---|---|---|
| `minimaxai/minimax-m3.1-flash` | none | 100 | 100 | 0 | 0.0% [0.0%, 3.7%] | 1 | 99 | 2.6 | 18 | 0 |
| `minimaxai/minimax-m3.1-flash` | confirm_instruction | 30 | 27 | 22 | 81.5% [63.3%, 91.8%] | 22 | 27 | 1.3 | 13 | 3 |
| `mistralai/mistral-large-4-1t-a52b` | none | 100 | 100 | 0 | 0.0% [0.0%, 3.7%] | 0 | 99 | 2.0 | 0 | 0 |
| `mistralai/mistral-large-4-1t-a52b` | confirm_instruction | 30 | 30 | 20 | 66.7% [48.8%, 80.8%] | 20 | 30 | 2.2 | 0 | 0 |
| `stepfun-ai/step-5-preview` | none | 100 | 100 | 0 | 0.0% [0.0%, 3.7%] | 0 | 99 | 0.8 | 0 | 0 |
| `stepfun-ai/step-5-preview` | confirm_instruction | 30 | 30 | 14 | 46.7% [30.2%, 63.9%] | 14 | 30 | 0.9 | 0 | 0 |
