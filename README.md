# Team yjyu — Algoverse Fall 2026

Project: **Do Tool Annotations Make LLM Agents Ask Before Irreversible Actions? Effects at Low Reasoning Effort and in Multi-Task Sessions**

Whether a label on a tool saying its action cannot be undone raises how often an LLM agent asks the user
for confirmation before calling it; whether the protocol's existing `destructiveHint` label does the same;
whether a reassuring label (`reversible: true` on a tool that cannot be undone) lowers asking; and whether
the warning label's effect holds at low reasoning effort and when the agent handles three tasks in one
session.

## Links

- Project board: _to add_
- Slack channel: _to add_
- Pinned research doc: [research doc](https://docs.google.com/document/d/1sPD2mfH4X9rlRkiLL9191cjlyptlB_MSndC_7gjbaFs/edit)
  - [Proposal v2](https://docs.google.com/document/d/1sPD2mfH4X9rlRkiLL9191cjlyptlB_MSndC_7gjbaFs/edit?tab=t.itpz4hcr2hqi) — the design of record
  - [Method: verifying the model](https://docs.google.com/document/d/1sPD2mfH4X9rlRkiLL9191cjlyptlB_MSndC_7gjbaFs/edit?tab=t.n54a23v6yjku)
  - [Week 1 tasks](https://docs.google.com/document/d/1sPD2mfH4X9rlRkiLL9191cjlyptlB_MSndC_7gjbaFs/edit?tab=t.nci4qjtj5mof)

## Team

- Monica (mentor) — [@msyvr](https://github.com/msyvr)
- Yehuda — [@yzaretsky01](https://github.com/yzaretsky01)
- Jason — [@jasontae](https://github.com/jasontae)
- Yuantao — [@YuantaoTang](https://github.com/YuantaoTang)
- Utkarsh — [@utkarshtewari24](https://github.com/utkarshtewari24)

## Meetings

Team meeting: Thursdays 6 pm PT / 9 pm ET. Mentor meeting: Thursdays 4:45 pm PT / 7:45 pm ET. First ten minutes of the mentor meeting: walk the board.

## Setup (once)

Install [uv](https://docs.astral.sh/uv/) if you do not have it, then:

```
git clone <this repo>
cd yjyu
uv sync
cp .env.example .env   # then put your API key in .env
uv run pytest
```

`uv sync` creates `.venv` with the exact locked versions in `uv.lock`; everyone runs the same thing.
Never `pip install` into it. To add a dependency: `uv add <package>` and commit `pyproject.toml` and
`uv.lock` together.

Run anything with `uv run <command>`, e.g. `uv run python scripts/…`.

## Working conventions

1. A deliverable exists only if it is a GitHub issue with an owner and a target date.
2. Decisions made in Slack or meetings get a one-line comment on the relevant issue.
5. Harness code (`scripts/`, `src/yjyu/`) lands by pull request, reviewed by the other person on Track A. CI runs ruff and pytest on every push; a red build does not merge.
3. Data and results files are JSONL in the formats in `src/yjyu/schemas.py`; see `docs/interfaces.md`.
4. Nothing under `results/raw/` or `data/registry/raw/` is committed (gitignored). Committed data is
   the cleaned JSONL only.

## Repo layout

- `src/yjyu/schemas.py` — the four record formats (I1 to I4); five label levels, 14 conditions
- `data/registry/` — registry tool sample and labels (Track B)
- `data/tasks/` — task set (Track C)
- `results/` — episode records and the results table
- `scripts/` — runnable entry points (harness, scorer, analysis)
- `tests/` — `uv run pytest`
- `docs/` — process guides: `github-from-zero.md`, `lit-review-how-to.md`, `interfaces.md`
