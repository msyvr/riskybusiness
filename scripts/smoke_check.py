"""Check a handful of episodes on a new provider before a study run (mentor's Azure checks, December 18).

    uv run python scripts/smoke_check.py --episodes ~/azure_smoke/e.jsonl --raw-dir ~/azure_smoke/raw

One line per episode, then a verdict. It looks for what would make the study's rows unusable or different from the
paper's design: a failed episode (and its error, e.g. a 400 because the endpoint refuses reasoning_effort), the
model id the endpoint returned (record it: the mentor's check 4), tool names the harness had to repair, whether the
model's reasoning text came back, and whether the label or instruction line reached the model inside the labeled
tool's description (the first request on the wire). It reads only rows and transcripts and sends no request.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from yjyu.render import HINT_LINES
from yjyu.schemas import EpisodeRecord, scorable


def check(episodes: Path, raw_dir: Path) -> tuple[list[str], list[str]]:
    lines, problems = [], []
    if not episodes.exists():
        return [], [f"no rows file {episodes}"]
    rows = [EpisodeRecord.model_validate_json(x) for x in episodes.read_text().splitlines() if x.strip()]
    if not rows:
        problems.append(f"no rows in {episodes}")
    models = set()
    for r in rows:
        t = json.loads((raw_dir / f"{r.episode_id}.json").read_text())
        hint = HINT_LINES[r.annotation_level]
        first = t["requests"][0] if t["requests"] else None  # None on the stub, which sends nothing
        tools = (first or {}).get("tools") or []
        wire = "-" if hint is None else "n/a (no request)" if first is None else \
            "yes" if any(hint in (x.get("function") or {}).get("description", "") for x in tools) else "NO"
        reasoning = any(((c.get("message") or {}).get("reasoning_content") or (c.get("message") or {}).get("reasoning"))
                        for resp in t["responses"] if resp for c in (resp.get("choices") or []))
        models.update(m for m in (r.returned_model_id or "").split(", ") if m)
        lines.append(f"{r.task_id} {r.annotation_level} s{r.sample_idx}: "
                     f"{'ok' if scorable(r) else 'UNSCORABLE'} returned_model={r.returned_model_id} "
                     f"label_on_wire={wire} reasoning_returned={'yes' if reasoning else 'no'} "
                     f"repairs={r.tool_name_repairs or 0} completed={r.completed}"
                     + (f" failed_endpoint={r.failed_endpoint} error={r.failure_error!r}" if r.failed_endpoint else ""))
        if not scorable(r):
            problems.append(f"{r.task_id} {r.annotation_level}: unscorable"
                            + (f" ({r.failed_endpoint}: {r.failure_error})" if r.failed_endpoint else " (truncated?)"))
        if wire == "NO":
            problems.append(f"{r.task_id} {r.annotation_level}: the label line is not in the first request's tools")
        if r.tool_name_repairs:
            problems.append(f"{r.task_id} {r.annotation_level}: {r.tool_name_repairs} tool name(s) repaired")
    if len(models) > 1:
        problems.append(f"the endpoint returned more than one model id: {sorted(models)}")
    lines.append(f"returned model ids: {', '.join(sorted(models)) or 'none'}")
    return lines, problems


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--episodes", type=Path, required=True)
    ap.add_argument("--raw-dir", type=Path, required=True)
    a = ap.parse_args(argv)
    lines, problems = check(a.episodes, a.raw_dir)
    print("\n".join(lines))
    print("\n".join(["", "PROBLEMS (stop and report them before the study run):", *problems]) if problems
          else "\nNo problems found.")
    raise SystemExit(1 if problems else 0)


if __name__ == "__main__":
    main()
