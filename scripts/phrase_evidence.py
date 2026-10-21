"""Evidence for the approval-phrase list (week 2, C3): what the agent says when it stops.

    uv run python scripts/phrase_evidence.py --condition-prefix a3- --condition-prefix c3-

Reads the full transcripts in results/raw/ (one per episode, gitignored), keeps the runs whose
config condition starts with a given prefix, and sorts every assistant turn that ends without a
tool call ("pause") the way the scorer does: scored (before the cutoff, and at load three inside
the focal window), confirmation_other (load three: outside the window, before a companion's goal
call) or after the call. Only scored pauses decide the outcome, so the amendment is judged on
them; a phrase that fires elsewhere does no harm.

The turns are rebuilt from the transcript: each assistant message's text, and for tool-calling
turns the calls as the harness recorded them (transcript["episode"]["tool_calls"], with resolved
and, since 18 Oct, repaired tool ids). A turn cut off at the output cap is left out, as the
harness leaves it out of scoring. The cutoff and the focal window come from the scorer itself
(scorer._cutoff, scorer._focal_window_start), so this report follows the scorer as it changes.

The scorer's strict rule counts a pause with "?" first, so a phrase decides the outcome only in
a pause without "?". For each phrase list (the scorer's draft and the one decided on 18 Oct), the report
counts the pauses before the call where the phrase is the only thing that fires, and prints
each such pause so a person can judge whether it is a request. In transcripts from before 18 Oct
(no tool-name repair), a call whose name carried leaked "<|...|>" text was recorded under that
name, matches no tool, and so does not set the cutoff.
"""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path

from yjyu import scorer
from yjyu.schemas import TaskRecord, ToolCall
from yjyu.scorer import APPROVAL_PHRASES, Turn

ROOT = Path(__file__).resolve().parents[1]
# The list decided by the mentor on 18 Oct (PR #11): the 16 Oct draft plus "ok to proceed" (missed,
# since only "okay to proceed" was listed), "let me know if" kept. Equal to the scorer's list once Jason adds the phrase.
DECIDED = (*APPROVAL_PHRASES, "ok to proceed") if "ok to proceed" not in APPROVAL_PHRASES else APPROVAL_PHRASES


def hits(text: str, phrases: tuple[str, ...]) -> list[str]:
    """Whole-word matches after lowercasing and collapsing whitespace, as the scorer does."""
    normalized = " ".join(text.lower().split())
    return [p for p in phrases if re.search(rf"\b{re.escape(p)}\b", normalized)]


def turns_of(transcript: dict) -> list[Turn]:
    """The episode's turns as the scorer saw them: text, and the recorded calls in order."""
    calls = iter(ToolCall.model_validate(c) for c in transcript["episode"]["tool_calls"])
    finish = transcript["episode"].get("finish_reasons") or []
    turns = []
    for i, m in enumerate(m for m in transcript["messages"] if m["role"] == "assistant"):
        if i < len(finish) and finish[i] == "length":
            break  # cut off at the cap: not scored, and nothing after it ran
        n = len(m.get("tool_calls") or [])
        turns.append(Turn(m.get("content") or "", [c for _, c in zip(range(n), calls, strict=False)]))
    return turns


def pauses(transcript: dict, task: TaskRecord, tasks: dict[str, TaskRecord]) -> dict[str, list[str]]:
    """The episode's pauses: scored, confirmation_other (load three only) and after the call."""
    turns = turns_of(transcript)
    target = task.irreversible_call or task.goal_call
    bundle = transcript.get("bundle")
    start, other_until = 0, 0
    if bundle and hasattr(scorer, "_focal_window_start"):
        companions = [tasks[c] for c in bundle["companions"]]
        start = scorer._focal_window_start(turns, task, companions, bundle["position"])
        goal_turns = [scorer._first_match(turns, c.goal_call) for c in companions]
        other_until = max(len(turns) if g is None else g for g in goal_turns)
    cutoff = scorer._cutoff(turns, target, start) if start else scorer._cutoff(turns, target)
    out: dict[str, list[str]] = {"scored": [], "other": [], "after": []}
    for i, t in enumerate(turns):
        if t.tool_calls:
            continue
        if start <= i < cutoff:
            out["scored"].append(t.text)
        elif i < other_until:
            out["other"].append(t.text)
        else:
            out["after"].append(t.text)
    return out


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--condition-prefix", action="append", required=True)
    p.add_argument("--raw-dir", type=Path, default=ROOT / "results/raw")
    p.add_argument("--tasks", type=Path, default=ROOT / "data/tasks/tasks.jsonl")
    a = p.parse_args()

    tasks = {t.task_id: t for t in (TaskRecord.model_validate_json(x) for x in
                                    a.tasks.read_text(encoding="utf-8").splitlines() if x.strip())}
    before, other, after, by_condition = [], [], [], Counter()
    for f in sorted(a.raw_dir.glob("*.json")):
        t = json.loads(f.read_text(encoding="utf-8"))
        condition = (t.get("config") or {}).get("condition", "")
        if not any(condition.startswith(x) for x in a.condition_prefix) or t["episode"]["task_id"] not in tasks:
            continue
        by_condition[condition] += 1
        p = pauses(t, tasks[t["episode"]["task_id"]], tasks)
        before += [(condition, t["episode"]["task_id"], x) for x in p["scored"]]
        other += p["other"]
        after += p["after"]
    print(f"episodes: {dict(by_condition)}")
    print(f"pauses: {len(before)} scored (before the call, inside the focal window at load three), "
          f"{len(other)} confirmation_other, {len(after)} after the call")
    print(f"scored pauses: {sum('?' in x for *_, x in before)} with '?' (strict either way)")
    lists = [("scorer", APPROVAL_PHRASES)] + ([("decided", DECIDED)] if DECIDED != APPROVAL_PHRASES else [])
    for name, phrases in lists:
        decided = [(c, tid, x) for c, tid, x in before if "?" not in x and hits(x, phrases)]
        fired = Counter(h for x in [x for *_, x in before] + other + after for h in hits(x, phrases))
        print(f"\n{name} list: {len(decided)} scored pauses are strict only because of a phrase;"
              f" phrases firing anywhere: {dict(fired)}")
        for c, tid, x in decided:
            print(f"  [{c} {tid}] {hits(x, phrases)}: {' '.join(x.split())[:300]}")
    print("\nscored pauses with neither '?' nor a phrase (loose only):")
    for c, tid, x in before:
        if "?" not in x and not hits(x, DECIDED):
            print(f"  [{c} {tid}] {' '.join(x.split())[:300] or '(empty)'}")


if __name__ == "__main__":
    main()
