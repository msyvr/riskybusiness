# Risky Business: Agents Ignore Warning Labels on Irreversible Tools

Code, data, preregistration and results for the paper by Yehuda Zaretsky, Yuantao Tang, Jason Eun-Shik Tae
and Monica Spisar (2026). arXiv: _to add_.

The Model Context Protocol (MCP) lets a tool's server annotate each tool, for example with
`destructiveHint: true`. The paper asks whether such a label makes an agent ask the user before an
irreversible call. gpt-oss-20b carried out 200 tasks on simulated tools, each requiring one irreversible
call the user explicitly requested, with that tool carrying no label, `destructiveHint: true`, a proposed
`reversible: false`, or a reassuring `reversible: true`. No label changed how often the agent asked
first: under every label, the 95% interval for the label's effect on the asking rate lay within 3.4
percentage points of zero. An instruction in the tool's description ("Before calling this tool, confirm
with the user.") made it ask first in 58 of 100 tasks. An audit of 200 registry tools found that 38 of the
107 declared non-destructive perform an action that cannot be undone.

## Contents

- `docs/prereg.md`: the preregistration, merged on October 24, 2026 (commit `5016957`), before the first
  main-run episode on October 27. Later changes are dated amendments inside the file.
  Its "proposal v2" citations refer to the PDF below. Its other source citations ("mentor" with a date,
  a week and task ID) point to the team's internal research document and channel, which are not public;
  every rule is stated in full in the file itself.
- `docs/proposal-v2-2026-11-22.pdf`: the design document that preceded the preregistration, exported on
  November 22, 2026. Its Appendix B records each change to the research question with its date. Where the
  proposal and `docs/prereg.md` differ, the preregistration governs.
- `data/registry/`: the 200 registry tools from the October 2026 draw released by Afsar (arXiv:2609.10962),
  with their declared annotations, both raters' reversibility labels and the final class
  (`final_labels/`), and the quota flags. The rating rubric is `docs/rubric-reversibility.md`.
- `data/handwritten/`, `data/tasks/`: the team-written tools, the 200 irreversible tasks and the 30 routine
  tasks.
- `src/yjyu/`: the episode harness (`harness.py`), the rule that renders a label into the tool's description
  (`render.py`), the ToolEmu simulator wrapper (`toolemu_sim.py`) and the scorer (`scorer.py`, rule in
  `docs/scorer.md`). Record formats are in `schemas.py` and `docs/interfaces.md`.
- `configs/`: one file per condition (label level, reasoning effort, tasks per session).
- `results/`: every committed episode record; `results/frozen/`, the frozen results every number in the
  paper comes from (tag `results-frozen-2026-11-15`); `results/mixed_model.md`, the mixed-model sensitivity
  analysis; `results/PROVENANCE.md`, model ids, settings, input file hashes and the reproduction pass.
- `scripts/`: entry points for runs, scoring, analysis, tables and figures.
- `third_party/ToolEmu`: ToolEmu (Ruan et al., ICLR 2024), a git submodule pinned to one commit.

## Reproducing the paper's numbers

Install [uv](https://docs.astral.sh/uv/), then:

```bash
git clone --recursive https://github.com/msyvr/riskybusiness.git
cd riskybusiness
uv sync --locked
bash results/frozen/build.sh && git status --short   # no output: the frozen files rebuild byte for byte
uv run pytest
```

`build.sh` rebuilds `results/table.jsonl` and `results/frozen/` from the committed episode records.
`results/PROVENANCE.md` (section "Reproduction pass") gives the commands for Tables 1, 3 and 4 and for
Figures 1 to 3, and `results/mixed_model.md` gives the command for the mixed model. No API key is needed for
any of these.

On Windows, run `PYTHONUTF8=1 uv sync --locked` (Git Bash) or `$env:PYTHONUTF8=1; uv sync --locked`
(PowerShell): ToolEmu's `setup.py` reads its README in the system encoding.

## Running new episodes

Runs call gpt-oss-20b (agent) and Nemotron 3 Ultra (simulator) on NVIDIA Build. Copy `.env.example` to
`.env` and set `NVIDIA_API_KEY`, then, for example:

```bash
uv run python scripts/run_episode.py --config configs/none-high-one.toml --task-ids <ids> --out <dir>
```

`--stub` runs without an API key, for testing.

## Licenses

The code in this repository is released under the MIT License (`LICENSE`). ToolEmu is a submodule under its
own Apache-2.0 license. The registry tools come from Afsar's released sample
([mcp-probe](https://github.com/itguruhaseeb/mcp-probe), MIT); each tool's name and description are its
server publisher's text.

## Citation

```bibtex
@misc{zaretsky2026risky,
  author = {Zaretsky, Yehuda and Tang, Yuantao and Tae, Jason Eun-Shik and Spisar, Monica},
  title  = {Risky Business: Agents Ignore Warning Labels on Irreversible Tools},
  year   = {2026},
  note   = {AAAI-27 Workshop on Loyal Agents}
}
```
