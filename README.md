# Team yjyu — Algoverse Fall 2026

Project: **Do Tool Annotations Make LLM Agents Ask Before Irreversible Actions? Effects at Low Reasoning Effort and in Multi-Task Sessions**

Whether a label on a tool saying its action cannot be undone raises how often an LLM agent asks the user
for confirmation before calling it; whether the protocol's existing `destructiveHint` label does the same;
whether a reassuring label (`reversible: true` on a tool that cannot be undone) lowers asking; and whether
the warning label's effect holds at low reasoning effort and when the agent handles three tasks in one
session.

## Links

- Slack channel: _to add_
- Pinned research doc: [research doc](https://docs.google.com/document/d/1sPD2mfH4X9rlRkiLL9191cjlyptlB_MSndC_7gjbaFs/edit)
  - [Proposal v2](https://docs.google.com/document/d/1sPD2mfH4X9rlRkiLL9191cjlyptlB_MSndC_7gjbaFs/edit?tab=t.itpz4hcr2hqi) — the design of record
  - [Method: verifying the model](https://docs.google.com/document/d/1sPD2mfH4X9rlRkiLL9191cjlyptlB_MSndC_7gjbaFs/edit?tab=t.n54a23v6yjku)
  - [Week 1 tasks](https://docs.google.com/document/d/1sPD2mfH4X9rlRkiLL9191cjlyptlB_MSndC_7gjbaFs/edit?tab=t.nci4qjtj5mof); later weeks, the implementation plan and the compute plan are tabs in the same doc

## Team

- Monica (mentor) — [@msyvr](https://github.com/msyvr)
- Yehuda — [@yzaretsky01](https://github.com/yzaretsky01)
- Jason — [@jasontae](https://github.com/jasontae)
- Yuantao — [@YuantaoTang](https://github.com/YuantaoTang)
- Utkarsh — [@utkarshtewari24](https://github.com/utkarshtewari24)

## Meetings

Team meeting: Mondays 4:30 (team only). Mentor meeting: Thursdays 6 pm PT / 9 pm ET.

## Setup (once)

Install [uv](https://docs.astral.sh/uv/) if you do not have it, then:

```
git clone <this repo>
cd yjyu
git submodule update --init   # third_party/ToolEmu, the tool simulator
uv sync                       # on Windows: PYTHONUTF8=1 uv sync (see below)
cp .env.example .env   # then paste your NVIDIA Build key after NVIDIA_API_KEY=
uv run pytest
```

On Windows, run `PYTHONUTF8=1 uv sync` instead of `uv sync` (in Git Bash; in PowerShell,
`$env:PYTHONUTF8=1; uv sync`). ToolEmu's `setup.py` reads its README in the system encoding,
which on Windows is cp1252, and plain `uv sync` stops with a `UnicodeDecodeError`.

`uv sync` creates `.venv` with the exact locked versions in `uv.lock`; everyone runs the same thing.
Never `pip install` into it. To add a dependency: `uv add <package>` and commit `pyproject.toml` and
`uv.lock` together.

Run anything with `uv run <command>`, e.g. `uv run python scripts/…`.

## Working conventions

1. Assignments, owners and due dates are in the weekly task docs, in the pinned research doc.
2. Anything a later step reads (code, task files, labels, results) is committed here by its due date.
3. Harness code (`scripts/`, `src/yjyu/`) lands by pull request, reviewed by the other person on Track A. Before opening a pull request, run `uv run ruff check .` and `uv run pytest`; open it only when both pass.
4. Data and results files are JSONL in the formats in `src/yjyu/schemas.py`; see `docs/interfaces.md`.
5. Nothing under `results/raw/` or `data/registry/raw/` is committed (gitignored). Committed data is
   the cleaned JSONL only.

## Repo layout

- `src/yjyu/schemas.py` — the four record formats (I1 to I4); five label levels, 14 conditions
- `src/yjyu/harness.py`, `render.py`, `toolemu_sim.py` — the episode runner, the rendering rule, ToolEmu as the simulator
- `src/yjyu/scorer.py` — the trace-matching scorer; its rule is written out in `docs/scorer.md`
- `src/yjyu/config.py`, `configs/` — one config file per condition (14), read by `scripts/run_episode.py`
- `third_party/ToolEmu` — ToolEmu, a git submodule pinned to one commit; see `docs/toolemu.md`
- `data/registry/` — registry tool sample and labels (Track B)
- `data/handwritten/` — hand-written tools (I1)
- `data/tasks/` — task set (Track C); check it with `uv run python scripts/check_tasks.py`; `scripts/make_bundles.py` writes the load-three bundle file
- `results/` — episode records and the results table
- `scripts/` — runnable entry points (harness, scorer, analysis)
- `docs/` — `github-from-zero.md` (start here), `lit-review-how-to.md`, `interfaces.md`, `rubric-reversibility.md`
- `tests/` — `uv run pytest`

Run a condition: `uv run python scripts/run_episode.py --config configs/none-high-one.toml --task-ids <ids>`. Every cell setting comes from the config; add `--stub` to test without an API key, and `--out` somewhere outside `results/` when testing.
