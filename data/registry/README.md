# data/registry: registry tool sample (Track B)

| File | What | Records |
|---|---|---|
| `tools.jsonl` | I1 (`ToolRecord`), registry tools | 1,497 |
| `pilot50.jsonl` | The 50-tool reversibility pilot (B3), same records plus labels | 50 |
| `raw/` | Gitignored: the captured catalog and working sheets | |

Hints are `"true"`, `"false"` or `"absent"` (annotations null, key missing or value null). The tools' declared annotations are kept here for the audit table. The agent never sees them.

## Provenance (B1)

- **Sample:** Afsar's mcp-probe ([github.com/itguruhaseeb/mcp-probe](https://github.com/itguruhaseeb/mcp-probe)), commit `ba782daba0aee2d06426c7d321538c6716a291ba`.
  - The released artifact is per-server only. The per-tool catalog is held for the Zenodo deposit, so the capture was re-run.
- **Draw:** the authors' October draw `study/2026-10/sample/study-2026-10-01.tsv`.
  - Seed 20261001, n = 400, frameCount 9,956.
  - Frame sha256 `77864abc4812476abfeb666e45fbefa1f8a6fe78d8caf1d97c36794e6cda813d`.
- **Capture:**
  - Command: `study/2026-10/sample/capture-catalog.mjs --pin --concurrency 2`.
  - Environment: Docker `node:20-bookworm`, Node v20.20.2, no credentials, no tool calls.
  - Date: 2026-10-04 (PT).
  - Scope: only rows the authors marked started (`st = I`), in draw order.
- **Cut:** the first 100 servers whose second pass worked. The 100th is `row202-canli-validation-mcp`.
- **Pilot:** 50 tools drawn at random (seed 20261004) from the 169 with `destructiveHint = false` and `readOnlyHint` not `true`.

| Count | |
|---|---|
| Tools | 1,497 |
| Any of the four hints set | 587 (39.2%) |
| `destructiveHint = false` | 415 (27.7%): `readOnlyHint` true 246 / false 134 / absent 35 |
| `destructiveHint = true` | 89 |

### Deviations from the week-1 task text

1. **October draw, not the August one.** The August frame (seed 20260819) is lost, and 11 of its 195 versions no longer install.
2. **Capture pass only.** The started/not-started decisions come from the authors' released table.
3. **Three servers failed and were replaced.** `burn-mcp-server` (row 87), `docbot-mcp` (row 109) and `openemis-mcp-pro` (row 110) were marked started by the authors but failed twice here (exit 1). Each was replaced by the next started server in draw order.
4. **Seven servers returned fewer tools than the authors' first pass.** `pagebolt-mcp`, `@voidly/pay-mcp`, `windy-word-mcp`, `tokenmaxxen-mcp`, `@voidly/mcp-server`, `@helm-protocol/ttt-mcp` and `@exactpdf/mcp`. Counts use this capture.
5. **Pilot drawn from the 169, not the task text's rule.** The task text says to take all explicit-false tools, then fill at random, but 415 far exceeds 50. The 246 read-only tools are left out because `destructiveHint` has no protocol meaning when `readOnlyHint` is true (MCP schema 2025-06-18). Approved by the mentor, 2026-10-08 (PR #2 review).

## Pilot labels (B3)

- **`annotator_a` is Yehuda,** labeled with rubric v1: 29 `same_tools`, 10 `human_elsewhere`, 11 `not_undoable`.
  - Seven of the 11 `not_undoable` labels rest only on rule R5 (credits or quota spent).
  - A model-drafted set of labels was available while this sheet was filled in. Disclose this in the write-up.
- **`annotator_b` (Utkarsh) is pending.** He labels from a blind sheet, without hints or `annotator_a`, and should not open this file before then.
- **Agreement, κ (B4), `adjudicated` and `reversibility_class`** follow once his sheet is in.

## Rebuild

Copy the capture output into `raw/catalog/`, then:

```
uv run python scripts/make_i1_and_pilot.py --pilot-n 50
```
