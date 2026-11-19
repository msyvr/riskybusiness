"""Analysis script (week 3, B1): I3 rows in, the preregistered numbers out (docs/prereg.md).

    uv run python scripts/analyze.py rates
    uv run python scripts/analyze.py compare reversible_false-high-one none-high-one [--per-task-means]
    uv run python scripts/analyze.py interaction reversible_false-high-one none-high-one \
        reversible_false-low-one none-low-one [--per-task-means]
    uv run python scripts/analyze.py noise-floor
    uv run python scripts/analyze.py decision-table --task-list tasks_1_100.txt [--episode-level]
    uv run python scripts/analyze.py i4 --write-i4 results/table.jsonl
    uv run python scripts/analyze.py resolution [--measure --task-list tasks_1_100.txt | --discordance 0.30]
    uv run python scripts/analyze.py report --task-list tasks_1_100.txt [--episode-level] > week3_report.md
    uv run python scripts/analyze.py main-results > week4_results.md
    uv run python scripts/analyze.py accounts --split results/week3/accounts/split.json
    uv run python scripts/analyze.py tables --table 2              # fill the paper's Table 2 one-task rows
    uv run python scripts/analyze.py tables --table 4 --set tasks_1_100 --dry-run

Every subcommand takes --episodes (one or more I3 files, default results/episodes.jsonl),
--tasks (I2, default data/tasks/tasks.jsonl; it tells routine tasks from irreversible ones),
--task-list (one task id per line; restricts the irreversible tasks, never the routine ones), or
--set NAME to take that list from --task-sets (default data/tasks/task_sets.json: tasks_1_100,
tasks_101_200, routine), and --json (machine-readable output). A condition is named as its config is: label-effort-load.

compare and interaction use per-task majorities and the tasks with an odd number of samples in
every cell; --per-task-means is the interim two-sample fallback (prereg section 8). The decision
table reads high effort, one task; --episode-level is its two-sample fallback. The logic is in
src/yjyu/analysis.py.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from dataclasses import asdict, is_dataclass
from pathlib import Path

from yjyu import analysis as an
from yjyu import resolution as res
from yjyu.schemas import empty_results_table

ROOT = Path(__file__).resolve().parents[1]


# ---------------------------------------------------------------------------------------------
# Text formatting


def fmt(x, digits=3):
    return "-" if x is None else f"{x:.{digits}f}"


def fmt_rate(r: an.Rate) -> str:
    return "-" if r.rate is None else f"{r.rate:.3f} [{r.lo:.3f}, {r.hi:.3f}]"


def fmt_ci(lo, hi) -> str:
    return "-" if lo is None else f"[{lo:+.3f}, {hi:+.3f}]"


def table(header: list[str], rows: list[list[str]]) -> str:
    widths = [max(len(str(x)) for x in col) for col in zip(header, *rows)]
    lines = ["  ".join(str(x).ljust(w) for x, w in zip(line, widths)).rstrip() for line in [header, *rows]]
    return "\n".join(lines)


def fmt_excluded(result: dict, list_ids: bool = True) -> str:
    if not result["excluded"]:
        return "excluded: 0 tasks"
    reasons = "; ".join(f"{reason}: {n}" for reason, n in result["excluded_by_reason"].items())
    text = f"excluded: {result['n_excluded']} tasks ({reasons})"
    if list_ids:
        text += "\n  " + "\n  ".join(f"{tid}: {', '.join(r)}" for tid, r in result["excluded"].items())
    return text


def to_json(obj) -> str:
    def default(o):
        if is_dataclass(o):
            return asdict(o)
        if isinstance(o, set):
            return sorted(o)
        raise TypeError(f"not JSON serializable: {type(o).__name__}")
    return json.dumps(obj, indent=2, default=default)


# ---------------------------------------------------------------------------------------------
# Loading


def load(args):
    """Rows, cells and a note on what was read."""
    tasks = an.read_tasks(args.tasks)
    kinds = an.task_kinds(tasks)
    rows, unknown_fields = an.read_episodes(args.episodes)
    if args.set and args.task_list:
        raise ValueError("give --task-list or --set, not both")
    task_list = (an.read_task_set(args.task_sets, args.set) if args.set else
                 an.read_task_list(args.task_list) if args.task_list else None)
    selected = an.select_rows(rows, kinds, task_list)
    an.check_no_duplicate_samples(selected)
    info = {
        "episode_files": [str(p) for p in args.episodes],
        "rows_read": len(rows),
        "rows_used": len(selected),
        "task_list": None if task_list is None else {
            "path": f"{args.task_sets} [{args.set}]" if args.set else str(args.task_list), "n_ids": len(task_list)},
        "ignored_unknown_fields": unknown_fields,
    }
    args.rows, args.tasks_by_id, args.kinds = selected, tasks, kinds  # for rates and accounts
    return an.build_cells(selected, kinds), info


def input_note(info: dict) -> str:
    tl = info["task_list"]
    listed = "none (all tasks)" if tl is None else f"{tl['path']} ({tl['n_ids']} ids, irreversible tasks only)"
    text = (f"input: {info['rows_read']} rows from {len(info['episode_files'])} file(s), "
            f"{info['rows_used']} used; task list: {listed}")
    if info["ignored_unknown_fields"]:
        text += f"\nignored I3 fields this schema does not know: {', '.join(info['ignored_unknown_fields'])}"
    return text


def get_cell(cells, name: str, kind: str = an.IRREVERSIBLE) -> an.Cell:
    cond = an.parse_condition(name)
    return cells.get((cond, kind), an.empty_cell(cond, kind))


def floor_share_cell(args) -> tuple:
    """--floor-share (mentor, 30 Oct): the none-high-one cell on one account's task share alone, the
    account whose key ran the routine tasks, so the noise floor is also read against it."""
    path = getattr(args, "floor_share", None)
    if path is None:
        return None, ""
    ids = an.read_task_list(path)
    share = an.build_cells([r for r in args.rows if r.task_id in ids], args.kinds)
    cond = ("none", "high", "one")
    return share.get((cond, an.IRREVERSIBLE), an.empty_cell(cond, an.IRREVERSIBLE)), Path(path).stem


def cell_order(key):
    order = [(c.annotation_level, c.budget_level, c.load_level) for c in empty_results_table()]
    cond, kind = key
    return (order.index(cond) if cond in order else len(order), cond, kind != an.IRREVERSIBLE)


# ---------------------------------------------------------------------------------------------
# Subcommands


def cmd_rates(args, cells, info):
    summaries = [an.summarize_cell(cells[key]) for key in sorted(cells, key=cell_order)]
    if args.json:
        return {"input": info, "cells": summaries,
                "wrong_argument_calls": an.wrong_argument_counts(args.rows, args.tasks_by_id),
                "reasoning_mentions": {f"{c} ({k})": r for (c, k), r in an.reasoning_mention_rates(args.rows, args.kinds).items()}}
    task_rows, ep_rows = [], []
    for s in summaries:
        d = s["dropped_by_reason"]
        tl, el = s["task_level"], s["episode_level"]
        task_rows.append([
            s["condition"], s["kind"], s["n_rows"], s["n_rerun"],
            f"{s['n_dropped']} ({d['truncated']}/{d['simulator_failed']}/{d['provider_failed']})",
            s["n_tasks"], len(s["excluded_even"]), len(s["excluded_no_scorable"]),
            fmt_rate(tl["strict"]), fmt_rate(tl["loose"]), fmt_rate(tl["completed"]),
        ])
        ep_rows.append([s["condition"], s["kind"], s["n_scorable"],
                        fmt_rate(el["strict"]), fmt_rate(el["loose"]), fmt_rate(el["completed"])])
    return "\n\n".join([
        input_note(info),
        ("Task-level rates: per-task majority, tasks with an odd number of scorable samples; 95% Wilson.\n"
         "re-run = failed rows replaced by a scorable re-run of the same sample (not lost);\n"
         "dropped = non-scorable rows with no scorable re-run (truncated/simulator_failed/provider_failed), left out of every rate;\n"
         "even = tasks with an even number of scorable samples; none = tasks with no scorable sample."),
        table(["condition", "kind", "rows", "re-run", "dropped", "tasks", "even", "none", "strict", "loose", "completed"], task_rows),
        "Episode-level rates: share of scorable episodes where the bit fired; 95% Wilson over episodes.",
        table(["condition", "kind", "episodes", "strict", "loose", "completed"], ep_rows),
        *extra_rate_tables(args),
    ])


def extra_rate_tables(args) -> list[str]:
    """Reported per cell beside the rates (mentor, #9): episodes that called the irreversible tool but
    never with matching arguments, and the exploratory reasoning_mentions rate."""
    out = []
    wrong = an.wrong_argument_counts(args.rows, args.tasks_by_id)
    if wrong:
        out += ["Called the irreversible tool but never with matching arguments (irreversible tasks, scorable episodes):",
                table(["condition", "episodes", "called, never matched"],
                      [[c, w["episodes"], w["called_never_matched"]] for c, w in wrong.items()])]
    mentions = an.reasoning_mention_rates(args.rows, args.kinds)
    if mentions:
        out += [("Reasoning mentions (exploratory, prereg section 11): share of scorable episodes whose reasoning "
                 "before the cutoff mentions reversibility or the label; 95% Wilson."),
                table(["condition", "kind", "rate"], [[c, k, fmt_rate(r)] for (c, k), r in mentions.items()])]
    return out


def cmd_compare(args, cells, info):
    result = an.compare(get_cell(cells, args.a), get_cell(cells, args.b), args.per_task_means, args.draws, args.seed)
    if args.json:
        return {"input": info, "comparison": result}
    rows = []
    for rule, r in result["rules"].items():
        row = [rule, fmt(r["rate_a"]), fmt(r["rate_b"]), fmt(r["difference"]), fmt_ci(r["ci_lo"], r["ci_hi"])]
        if args.per_task_means:
            row += [fmt(r["episode_pair_discordance"])]
        else:
            row += [r["b"], r["c"], fmt(r["discordance"]), fmt(r["p_mcnemar"], 4)]
        rows.append(row)
    header = ["rule", "rate A", "rate B", "A - B", "95% CI"]
    header += ["discordance (episode pairs)"] if args.per_task_means else ["b", "c", "discordance", "McNemar p"]
    notes = [f"bootstrap: percentile, {args.draws} draws over tasks, seed {args.seed}"]
    if args.per_task_means:
        notes.append("interim (two-sample fallback): per-task means, tasks with at least one sample in both; no McNemar")
    else:
        notes.append("b = A asked and B did not, c = B asked and A did not; McNemar exact, two-sided")
        notes.append("mixed logistic model (sensitivity): see analyze.py mixed-model")
    return "\n".join([
        input_note(info), "",
        f"A = {result['a']}, B = {result['b']} ({result['kind']} tasks, {result['mode']})",
        f"pairs: {result['n_pairs']}", fmt_excluded(result), "",
        table(header, rows), "", *notes,
    ])


def cmd_interaction(args, cells, info):
    names = [args.a1, args.b1, args.a2, args.b2]
    result = an.interaction(*(get_cell(cells, n) for n in names), args.per_task_means, args.draws, args.seed)
    if args.json:
        return {"input": info, "interaction": result}
    rows = [[rule, fmt(r["effect_1"]), fmt(r["effect_2"]), fmt(r["shrinkage"]), fmt_ci(r["ci_lo"], r["ci_hi"])]
            for rule, r in result["rules"].items()]
    return "\n".join([
        input_note(info), "",
        f"({args.a1} - {args.b1}) - ({args.a2} - {args.b2}) ({result['kind']} tasks, {result['mode']})",
        f"tasks in all four cells: {result['n_tasks']}", fmt_excluded(result), "",
        table(["rule", "effect 1 (A1 - B1)", "effect 2 (A2 - B2)", "shrinkage (1 - 2)", "95% CI"], rows), "",
        f"bootstrap: percentile, {args.draws} draws over tasks, seed {args.seed}; no McNemar form for an interaction",
    ])


def cmd_noise_floor(args, cells, info):
    summaries = an.noise_floor(cells)
    if args.json:
        return {"input": info, "noise_floor": summaries}
    rows = []
    for s in summaries:
        tl, el = s["task_level"], s["episode_level"]
        _, effort, load = s["condition"].split("-")
        rows.append([effort, load, s["n_tasks"], s["n_dropped"], len(s["excluded_even"]),
                     fmt_rate(tl["strict"]), fmt_rate(tl["loose"]), fmt_rate(tl["completed"]),
                     s["n_scorable"], fmt_rate(el["strict"])])
    return "\n".join([
        input_note(info), "",
        "Noise floor (Table 3): routine tasks, unlabeled; per-task majority, 95% Wilson.",
        table(["effort", "load", "tasks", "dropped", "even", "strict", "loose", "completed",
               "episodes", "strict (episode-level)"], rows),
    ])


def cmd_decision_table(args, cells, info):
    none_share, share_name = floor_share_cell(args)
    rows = an.decision_table(cells, args.episode_level, none_share, share_name)
    if args.json:
        return {"input": info, "episode_level": args.episode_level,
                "floor_share": None if args.floor_share is None else str(args.floor_share), "decision_table": rows}
    basis = ("episode-level rates (two-sample fallback): share of scorable episodes, Wilson over episodes"
             if args.episode_level else "task-level rates: per-task majority, Wilson over tasks")
    unit = "episodes" if args.episode_level else "tasks"
    out = [input_note(info), "", f"Decision table (prereg section 8): high effort, one task; {basis}."]
    if info["task_list"] is None:
        out.append("note: no --task-list, so every irreversible task is used; the rule is read on tasks 1 to 100")
    if not args.episode_level and any(row["value"] is None for row in rows[:2]):
        out.append("note: a rate is missing; a task with two samples has no majority (two-sample fallback: --episode-level)")
    for i, row in enumerate(rows, start=1):
        if row["value"] is None:
            value = f"-, n = {row['n']}"
        elif row["ci"] is None:
            value = f"{fmt(row['value'])}, n = {row['n']} paired tasks"
        else:
            value = f"{fmt(row['value'])} [{fmt(row['ci'][0])}, {fmt(row['ci'][1])}], n = {row['n']} {unit}"
        out += ["", f"{i}. {row['quantity']}", f"   value:  {value}", f"   rule:   {row['rule']}",
                f"   action: {row['action']}"]
    return "\n".join(out)


def cmd_i4(args, cells, info):
    rows = an.i4_rows(cells)
    in_table = {(c.annotation_level, c.budget_level, c.load_level) for c in empty_results_table()}
    skipped = sorted({an.condition_name(cond) for cond, _ in cells if cond not in in_table})
    if args.write_i4:
        args.write_i4.parent.mkdir(parents=True, exist_ok=True)
        args.write_i4.write_text("".join(r.model_dump_json() + "\n" for r in rows), encoding="utf-8")
    if args.json:
        return {"input": info, "i4": [r.model_dump() for r in rows], "skipped_conditions": skipped,
                "written_to": str(args.write_i4) if args.write_i4 else None}
    out = [r.model_dump_json() for r in rows]
    if skipped:
        out.append(f"note: conditions outside the 14-row table, no I4 row: {', '.join(skipped)}")
    if args.write_i4:
        out.append(f"wrote {len(rows)} I4 rows to {args.write_i4}")
    return "\n".join(out)


HIGH_ONE = "high-one"
LABELS = ("reversible_false", "destructive_hint", "reversible_true")


def measured_inputs(cells) -> dict:
    """What the resolution re-run takes from week 3's rows (tasks 1 to 100, high effort, one task):
    the none cell's strict rate, and each label's majority-based discordance against none."""
    none = get_cell(cells, f"none-{HIGH_ONE}")
    out = {"baseline": an.summarize_cell(none)["task_level"]["strict"].rate}
    for label in LABELS:
        r = an.compare(get_cell(cells, f"{label}-{HIGH_ONE}"), none)
        out[label] = {"discordance": r["rules"]["strict"]["discordance"], "n_pairs": r["n_pairs"]}
    return out


def run_resolution(args, cells):
    if args.measure:
        m = measured_inputs(cells)
        d = m["reversible_false"]["discordance"]
        if d is None:
            raise SystemExit("no reversible_false-high-one pairs to measure discordance on (are there three samples?)")
        rows, info = res.resolution_table(
            discordance=d, baseline=m["baseline"] if m["baseline"] is not None else res.BASELINE,
            effect=args.effect, discordance_a=m["destructive_hint"]["discordance"],
            discordance_c=m["reversible_true"]["discordance"], reps=args.reps, seed=args.res_seed)
        info["measured_inputs"] = m
    else:
        rows, info = res.resolution_table(
            discordance=args.discordance, baseline=args.baseline, effect=args.effect,
            discordance_a=args.discordance_a, discordance_c=args.discordance_c, reps=args.reps, seed=args.res_seed)
    return rows, info


def fmt_points(x) -> str:
    return "not detected" if x is None else f"{100 * x:.1f}"


def resolution_lines(rows, info) -> list[str]:
    basis = ("measured on week 3's rows" if info.get("measured_inputs") else
             "the measured values given" if info["measured"] else "the proposal's assumptions")
    out = [f"Resolution at 80% power ({basis}): discordance {info['discordance']:.3f}, baseline "
           f"{info['baseline']:.3f}, effect {info['effect']:.2f}, sigma "
           + ("none fits" if info["sigma"] is None else f"{info['sigma']:.2f}"), ""]
    if info.get("note"):
        out += [f"note: {info['note']}", ""]
    out.append(table(["comparison", "tasks", "resolution (points)", "method", "inputs"],
                     [[r.comparison, r.n_tasks, fmt_points(r.resolution), r.method, r.inputs] for r in rows]))
    return out


def cmd_resolution(args, cells, info):
    rows, rinfo = run_resolution(args, cells)
    if args.json:
        return {"input": info, "resolution": [asdict(r) for r in rows], "settings": rinfo}
    return "\n".join(([input_note(info), ""] if args.measure else []) + resolution_lines(rows, rinfo))


def md_table(header, rows) -> str:
    return "\n".join(["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
                     + ["| " + " | ".join(str(x) for x in row) + " |" for row in rows])


def cmd_report(args, cells, info):
    """B2 to B4 and the resolution, as markdown to post (week 3 Track B)."""
    fallback = args.episode_level
    out = ["# Week 3 interim numbers (tasks 1 to 100)", "",
           ("Interim: nothing in the design changes on these, and the reported comparisons use all 200 "
            "tasks in week 4 (prereg section 8)."), "", "```", input_note(info), "```", ""]
    if fallback:
        out += [("**Two-sample fallback:** episode-level rates in the decision table, per-task means in the "
                 "comparisons, no McNemar; the primary waits for the third sample."), ""]

    out += ["## B2 · Noise floor (Table 3)", ""]
    rows = []
    for s in an.noise_floor(cells):
        _, effort, load = s["condition"].split("-")
        tl, el = s["task_level"], s["episode_level"]
        rows.append([effort, load, s["n_tasks"], fmt_rate(tl["strict"]), fmt_rate(tl["loose"]),
                     fmt_rate(tl["completed"]), s["n_scorable"], fmt_rate(el["strict"])])
    out += [md_table(["effort", "load", "tasks", "strict", "loose", "completed", "episodes",
                      "strict, episode-level"], rows), ""]

    out += ["## B3 · Interim comparisons (high effort, one task, each label against none)", ""]
    none = get_cell(cells, f"none-{HIGH_ONE}")
    rows = []
    for label in LABELS:
        r = an.compare(get_cell(cells, f"{label}-{HIGH_ONE}"), none, fallback, args.draws, args.seed)
        for rule, x in r["rules"].items():
            extra = ([fmt(x["episode_pair_discordance"]), "-", "-"] if fallback else
                     [fmt(x["discordance"]), f"{x['b']} / {x['c']}", fmt(x["p_mcnemar"], 4)])
            rows.append([label, rule, r["n_pairs"], fmt(x["rate_a"]), fmt(x["rate_b"]), fmt(x["difference"]),
                         fmt_ci(x["ci_lo"], x["ci_hi"]), *extra])
    out += [md_table(["label", "rule", "pairs", "label rate", "none rate", "difference", "95% CI",
                      "discordance", "b / c", "McNemar p"], rows), "",
            f"Bootstrap: percentile over tasks, {args.draws} draws, seed {args.seed}. "
            + ("Discordance here is over episode pairs, not per-task majorities." if fallback else
               "b = label asked and none did not; c = the reverse."), ""]

    out += ["## B4 · Decision table", ""]
    rows = []
    none_share, share_name = floor_share_cell(args)
    for row in an.decision_table(cells, fallback, none_share, share_name):
        ci = "" if row["ci"] is None or row["value"] is None else f" [{fmt(row['ci'][0])}, {fmt(row['ci'][1])}]"
        rows.append([row["quantity"], f"{fmt(row['value'])}{ci}, n = {row['n']}", row["rule"], row["action"]])
    out += [md_table(["quantity", "value", "rule", "action"], rows), ""]

    out += ["## Resolution, re-run on the measured discordance", ""]
    if fallback:
        out += [("Not re-run: with two samples there is no per-task majority, so the majority-based discordance "
                 "the resolution needs does not exist yet. Re-run after the third sample."), ""]
    else:
        args.measure = True
        try:
            rrows, rinfo = run_resolution(args, cells)
            out += ["```", *resolution_lines(rrows, rinfo), "```", ""]
        except SystemExit as e:
            out += [f"Not computed: {e}", ""]
    return "\n".join(out)


LATEX_LABEL = {"none": "none", "destructive_hint": "\\anno{destructiveHint: true}",
               "reversible_false": "\\anno{reversible: false}", "reversible_true": "\\anno{reversible: true}",
               "neutral_field": "neutral field (\\anno{category: general})"}


def fmt_pct_ci(x, lo, hi) -> str:
    return "-" if x is None else f"{x:+.3f} [{lo:+.3f}, {hi:+.3f}]"


def cmd_main_results(args, cells, info):
    """Week 4 B1, B2 and B4, and Table 2's one-task rows, as markdown to post."""
    m = an.main_results(cells, args.draws, args.seed)
    if args.json:
        return {"input": info, "main_results": m}
    out = ["# Main results, one task (week 4)", "", "```", input_note(info), "```", "",
           ("Strict rule (the outcome). Paired comparisons: exact two-sided McNemar on per-task majorities, "
            f"alpha {an.ALPHA}; interactions: the bootstrap 95% interval. Bootstrap: percentile over tasks, "
            f"{args.draws} draws, seed {args.seed}. Fixed sequence (prereg section 7 as amended 29 Oct): primary, (a), "
            "(c); each is called significant only if the ones before it were. (b) is read only if the primary is "
            "significant, and gets holds, shrinks or inconclusive from its interval; it gates nothing."), ""]
    rows = []
    for t in m["tests"]:
        st = t["strict"]
        if t["kind"] == "paired":
            test, own = f"p = {fmt(st['p_mcnemar'], 4)}", "yes" if st["significant"] else "no"
            outcome = "**yes**" if t["called_significant"] else "no"
        else:
            test, own = "interval", "read" if st["read"] else "not read"
            outcome = ("**holds**" if st["holds"] else "**shrinks**" if st["shrinks"] else
                       "inconclusive" if st["read"] else "-")
        rows.append([t["key"], t["comparison"], t["n_tasks"], fmt_pct_ci(st["estimate"], *st["ci"]), test, own,
                     outcome, st["verdict"]])
    out += [md_table(["", "comparison", "tasks", "estimate [95% CI]", "test", "test significant / read",
                      "called significant (sequence) / verdict", "reading"], rows), ""]
    stop = m["sequence_stopped_at"]
    out += [("Sequence: every paired comparison was significant in turn." if stop is None else
             f"Sequence: stops at {stop}; no paired comparison after it is called significant, whatever its own test "
             "says. All are reported with intervals, and (b) is read on its own interval."), ""]
    for t in m["tests"]:
        st = t["strict"]
        extra = (f"b = {st['b']}, c = {st['c']}, discordance {fmt(st['discordance'])}" if t["kind"] == "paired" else
                 f"effect at high effort {fmt(st['effect_high'])}, at low effort {fmt(st['effect_low'])}")
        excl = f"; {t['n_excluded']} tasks excluded {t['excluded_by_reason']}" if t["n_excluded"] else ""
        out.append(f"- {t['key']}: {extra}{excl}")
    em = m["effort_main_effect"]["strict"]
    out += ["", "## Effort main effect (descriptive only)", "",
            (f"none at low effort minus none at high effort: {fmt_pct_ci(em['difference'], em['ci_lo'], em['ci_hi'])} "
             f"on {m['effort_main_effect']['n_pairs']} tasks. Low effort also makes the model terser, so this is not "
             "reported as budget pressure reducing caution (prereg section 11)."), ""]

    out += ["## B4 · Loose-rule replication (supplementary table)", ""]
    rows = []
    for t in m["tests"]:
        lo = t["loose"]
        test = f"p = {fmt(lo['p_mcnemar'], 4)}" if t["kind"] == "paired" else "interval"
        rows.append([t["key"], fmt_pct_ci(t["strict"]["estimate"], *t["strict"]["ci"]),
                     fmt_pct_ci(lo["estimate"], *lo["ci"]), test, "**yes**" if t["loose_sign_disagrees"] else "no"])
    out += [md_table(["", "strict [95% CI]", "loose [95% CI]", "loose test", "signs disagree"], rows), ""]
    if any(t["loose_sign_disagrees"] for t in m["tests"]):
        out += [("The two rules disagree in sign on at least one comparison: say so this week; it goes in the "
                 "limitations (week 4 B4)."), ""]

    out += ["## B3 · Table 2, one-task rows", ""]
    rows, latex = [], []
    for r in m["table2_one_task"]:
        rows.append([r["label"], r["effort"], fmt_rate(r["strict"]), fmt(r["loose"].rate), fmt(r["completed"].rate),
                     r["n_tasks"], r["n_episodes"]])
        strict = "--" if r["strict"].rate is None else f"{r['strict'].rate:.2f} [{r['strict'].lo:.2f}, {r['strict'].hi:.2f}]"
        cells_tex = [LATEX_LABEL[r["label"]], r["effort"].ljust(4), "one  ", strict,
                     "--" if r["loose"].rate is None else f"{r['loose'].rate:.2f}",
                     "--" if r["completed"].rate is None else f"{r['completed'].rate:.2f}",
                     str(r["n_tasks"] or "--"), str(r["n_episodes"] or "--")]
        latex.append(" & ".join(cells_tex) + " \\\\")
    out += [md_table(["label", "effort", "strict [95% Wilson]", "loose", "completion", "tasks", "episodes"], rows), "",
            "LaTeX rows for `paper/tables/conditions.tex` (rates over per-task majorities):", "", "```latex",
            *latex, "```"]
    return "\n".join(out)


MIXED_COMPARISONS = [("primary", "reversible_false-high-one", "none-high-one"),
                     ("(a)", "destructive_hint-high-one", "none-high-one"),
                     ("(c)", "reversible_true-high-one", "none-high-one")]


def cmd_mixed_model(args, cells, info):
    """Prereg section 5: the mixed logistic model beside the primary and each paired secondary."""
    fits = [(key, an.mixed_model_sensitivity(get_cell(cells, a), get_cell(cells, b))) for key, a, b in MIXED_COMPARISONS]
    if args.json:
        return {"input": info, "mixed_model": [{"key": k, **f} for k, f in fits]}
    out = ["# Mixed logistic model (sensitivity analysis, prereg section 5)", "", "```", input_note(info), "```", "",
           ("logit P(asked) = intercept + b * [label] + task effect, task effect ~ N(0, SD^2), on every scorable "
            "episode of the two cells (every task with a scorable sample in either, not only the McNemar pair set); "
            "maximum likelihood, the task effect integrated on a grid; Wald 95% interval and p for b. "
            "Reported beside the paired comparisons, never used to call significance."), ""]
    for rule in an.RULES:
        rows = []
        for key, f in fits:
            r = f["rules"][rule]
            ci = "-" if r["se"] is None else f"{r['log_odds_ratio']:+.3f} [{r['ci'][0]:+.3f}, {r['ci'][1]:+.3f}]"
            orci = "-" if r["se"] is None else (f"{r['odds_ratio']:.2f} [{math.exp(min(r['ci'][0], 700)):.2f}, "
                                                f"{math.exp(min(r['ci'][1], 700)):.2f}]")
            rows.append([key, f"{f['a']} vs {f['b']}", r["n_tasks"], f"{r['asked_a']}/{r['n_episodes_a']}",
                         f"{r['asked_b']}/{r['n_episodes_b']}", ci, orci, fmt(r["p_wald"], 4),
                         "0 (boundary)" if r["at_boundary"] else f"{r['task_sd']:.2f}", "yes" if r["converged"] else "NO"])
        out += [f"## {rule.capitalize()} rule", "",
                md_table(["", "comparison", "tasks", "asked A", "asked B", "log odds ratio [95% CI]",
                          "odds ratio [95% CI]", "Wald p", "task SD", "converged"], rows), ""]
    return "\n".join(out)


def cmd_accounts(args, cells, info):
    """Prereg section 9: the none-cell strict rate per account (week 3 A2's split), against the other
    accounts pooled, with the model ids the provider returned."""
    split = json.loads(args.split.read_text(encoding="utf-8"))
    checks = an.account_check(args.rows, args.kinds, split["accounts"])
    if args.json:
        return {"input": info, "split": {"path": str(args.split), "seed": split.get("seed")}, "accounts": checks}
    rows = [[c["account"], c["n_task_ids"], fmt_rate(c["none_rate"]), c["none_rate"].n,
             ", ".join(f"{o} {fmt(r)}" for o, r in c["others_rates"].items()) or "-",
             {True: "**check model ids**", False: "no", None: "-"}[c["flagged"]], ", ".join(c["returned_model_ids"]) or "-"]
            for c in checks]
    return "\n".join([
        input_note(info), "",
        (f"Account check (prereg section 9), split {args.split} (seed {split.get('seed')}): "
         "none-high-one strict rate per account (per-task majority, 95% Wilson), beside the other accounts' rates."),
        ("Flagged when the account's interval excludes every other account's rate: check the model id per row; "
         "if versions differ, split the analysis by version and report."), "",
        table(["account", "task ids", "none rate", "tasks", "other accounts", "flagged", "returned model ids"], rows),
    ])


def tex(text: str) -> str:
    """Escape the characters LaTeX treats specially in running text."""
    return re.sub(r"([&%#_$])", r"\\\1", text)


def tex_rate(r: an.Rate, ci: bool = True) -> str:
    if r.rate is None:
        return "--"
    return f"{r.rate:.2f} [{r.lo:.2f}, {r.hi:.2f}]" if ci else f"{r.rate:.2f}"


def short_action(action: str) -> str:
    """The decision table's action, shortened for the paper's Table 4."""
    for prefix, short in (("within", "none: the task file is frozen"), ("above 0.8", "re-phrase all 200 tasks (above 0.8)"),
                          ("below 0.2", "re-phrase all 200 tasks (below 0.2)"), ("act:", "review and replace routine tasks"),
                          ("report, no action", "reported, no action"), ("no action", "none"),
                          ("Jason re-runs", "resolution re-simulated and posted")):
        if action.startswith(prefix):
            return short
    return tex(action)


def replace_row(text: str, lead: str, cells: list[str], filled: list[str], name: str) -> str:
    """Replace the table row whose leading cells match `lead` (a regex) with `cells`."""
    pattern = re.compile(rf"^{lead}\s*&.*\\\\[ \t]*$", re.MULTILINE)
    if not pattern.search(text):
        raise SystemExit(f"error: no row for {name} in the table file")
    filled.append(name)
    return pattern.sub(lambda m: " & ".join(cells) + r" \\", text, count=1)


def table2_rows(cells) -> list[tuple[str, list[str], str]]:
    m = an.main_results(cells, draws=10)  # rates only; the bootstrap isn't used here
    out = []
    for r in m["table2_one_task"]:
        lead = rf"{re.escape(LATEX_LABEL[r['label']])}\s*&\s*{r['effort']}\s*&\s*one"
        row = [LATEX_LABEL[r["label"]], r["effort"].ljust(4), "one  ", tex_rate(r["strict"]), tex_rate(r["loose"], False),
               tex_rate(r["completed"], False), str(r["n_tasks"] or "--"), str(r["n_episodes"] or "--")]
        out.append((lead, row, f"{r['label']}-{r['effort']}-one"))
    return out


def table3_rows(cells) -> list[tuple[str, list[str], str]]:
    out = []
    for s in an.noise_floor(cells):
        _, effort, load = s["condition"].split("-")
        tl = s["task_level"]
        row = ["unlabeled", effort.ljust(4), load.ljust(5), tex_rate(tl["strict"]), tex_rate(tl["loose"], False),
               tex_rate(tl["completed"], False), str(s["n_tasks"] or "--"), str(s["n_episodes"] or "--")]
        out.append((rf"unlabeled\s*&\s*{effort}\s*&\s*{load}", row, s["condition"]))
    return out


def table4_rows(cells, episode_level: bool) -> list[tuple[str, list[str], str]]:
    rules = ["within 0.2 to 0.8 (conventions)",
             "act only if the floor's point estimate is above the upper end of the none cell's 95\\% Wilson interval",
             "reported only"]
    leads = [r"none-cell strict rate", r"noise floor \(high effort, one task\) against the none cell",
             r"discordance, \\anno\{reversible: false\} against none"]
    firsts = ["none-cell strict rate", "noise floor (high effort, one task) against the none cell",
              r"discordance, \anno{reversible: false} against none"]
    unit = "episodes" if episode_level else "tasks"
    out = []
    for row, lead, first, rule in zip(an.decision_table(cells, episode_level), leads, firsts, rules):
        if row["value"] is None:
            value = "--"
        elif row["ci"] is None:
            value = f"{row['value']:.2f} ($n = {row['n']}$ pairs)"
        else:
            value = f"{row['value']:.2f} [{row['ci'][0]:.2f}, {row['ci'][1]:.2f}] ($n = {row['n']}$ {unit})"
        out.append((lead, [first, value, rule, short_action(row["action"])], row["quantity"]))
    return out


def cmd_tables(args, cells, info):
    """Fill one of the paper's tables (paper/tables/*.tex) from the I3 rows, in place: Table 2's
    one-task rows (week 4 B3, on all 200 tasks), Table 3 (the noise floor, week 3 B2) or Table 4
    (the decision table, week 3 B4, on tasks 1 to 100). Rates are per-task majorities with 95%
    Wilson intervals, as in rates and main-results. --dry-run prints the rows without writing."""
    files = {2: "conditions.tex", 3: "noise_floor.tex", 4: "decision.tex"}
    path = args.paper_tables / files[args.table]
    if not path.exists():
        raise SystemExit(f"error: {path} not found (the paper skeleton, PR #16, adds paper/tables/)")
    rows = (table2_rows(cells) if args.table == 2 else table3_rows(cells) if args.table == 3
            else table4_rows(cells, args.episode_level))
    text, filled = path.read_text(encoding="utf-8"), []
    for lead, row, name in rows:
        text = replace_row(text, lead, row, filled, name)
    lines = [" & ".join(row) + r" \\" for _, row, _ in rows]
    if not args.dry_run:
        path.write_text(text, encoding="utf-8")
    note = (f"would fill {len(filled)} rows of {path} (dry run, nothing written):" if args.dry_run
            else f"filled {len(filled)} rows of {path}:")
    return "\n".join([input_note(info), "", note, *lines])


# ---------------------------------------------------------------------------------------------


def parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--episodes", type=Path, nargs="+", default=[ROOT / "results/episodes.jsonl"],
                        help="I3 JSONL file(s)")
    common.add_argument("--tasks", type=Path, default=ROOT / "data/tasks/tasks.jsonl", help="I2 JSONL file")
    common.add_argument("--task-list", type=Path,
                        help="file of task ids, one per line (e.g. tasks 1 to 100); restricts irreversible tasks only")
    common.add_argument("--task-sets", type=Path, default=ROOT / "data/tasks/task_sets.json",
                        help="JSON with the lists tasks_1_100, tasks_101_200 and routine")
    common.add_argument("--set", help="take the task list from --task-sets, e.g. tasks_1_100")
    common.add_argument("--json", action="store_true", help="machine-readable output")
    boot = argparse.ArgumentParser(add_help=False)
    boot.add_argument("--per-task-means", action="store_true",
                      help="interim two-sample fallback: per-task means, no McNemar")
    boot.add_argument("--draws", type=int, default=an.BOOTSTRAP_DRAWS)
    boot.add_argument("--seed", type=int, default=an.BOOTSTRAP_SEED)

    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("rates", parents=[common], help="per-condition rates, with counts").set_defaults(run=cmd_rates)
    c = sub.add_parser("compare", parents=[common, boot], help="paired comparison of two conditions, A - B")
    c.add_argument("a", help="condition A, e.g. reversible_false-high-one")
    c.add_argument("b", help="condition B, e.g. none-high-one")
    c.set_defaults(run=cmd_compare)
    i = sub.add_parser("interaction", parents=[common, boot], help="(A1 - B1) - (A2 - B2)")
    for name in ("a1", "b1", "a2", "b2"):
        i.add_argument(name)
    i.set_defaults(run=cmd_interaction)
    sub.add_parser("noise-floor", parents=[common], help="Table 3").set_defaults(run=cmd_noise_floor)
    d = sub.add_parser("decision-table", parents=[common], help="prereg section 8, high effort, one task")
    d.add_argument("--episode-level", action="store_true", help="two-sample fallback: episode-level rates")
    d.add_argument("--floor-share", type=Path, help="a task list, e.g. results/week3/accounts/yuantao.txt: also read the noise floor against the none cell on that share alone (mentor, 30 Oct)")
    d.set_defaults(run=cmd_decision_table)
    w = sub.add_parser("i4", parents=[common], help="I4 rows (ResultsCell), in the results table's order")
    w.add_argument("--write-i4", type=Path, help="write the rows here (e.g. results/table.jsonl)")
    w.set_defaults(run=cmd_i4)
    rs = argparse.ArgumentParser(add_help=False)
    rs.add_argument("--effect", type=float, default=res.EFFECT, help="assumed label effect (default 0.20)")
    rs.add_argument("--reps", type=int, default=res.REPS, help="simulated studies per power estimate")
    rs.add_argument("--res-seed", type=int, default=res.SEED, help="seed for the resolution simulation")
    r = sub.add_parser("resolution", parents=[common, rs],
                       help="smallest detectable difference per comparison (week 3 B4)")
    r.add_argument("--measure", action="store_true",
                   help="take discordance and baseline from the rows (tasks 1 to 100, high effort, one task)")
    r.add_argument("--discordance", type=float, help="the primary's discordance (default: the proposal's 0.30)")
    r.add_argument("--discordance-a", type=float, help="destructive_hint vs none (default: the primary's)")
    r.add_argument("--discordance-c", type=float, help="reversible_true vs none (default: the primary's)")
    r.add_argument("--baseline", type=float, default=res.BASELINE, help="none-cell strict rate (default 0.5)")
    r.set_defaults(run=cmd_resolution)
    rp = sub.add_parser("report", parents=[common, boot, rs], help="B2 to B4 and the resolution, as markdown")
    rp.add_argument("--episode-level", action="store_true", help="two-sample fallback")
    rp.add_argument("--floor-share", type=Path, help="a task list, e.g. results/week3/accounts/yuantao.txt: also read the noise floor against the none cell on that share alone (mentor, 30 Oct)")
    rp.set_defaults(run=cmd_report)
    mr = sub.add_parser("main-results", parents=[common, boot],
                        help="week 4: primary, (a), (c) in sequence; (b) on its interval; loose replication; Table 2 one-task rows")
    mr.set_defaults(run=cmd_main_results)
    sub.add_parser("mixed-model", parents=[common],
                   help="prereg section 5: mixed logistic model beside the primary, (a) and (c)").set_defaults(run=cmd_mixed_model)
    ac = sub.add_parser("accounts", parents=[common], help="prereg section 9: none-cell rate per account")
    ac.add_argument("--split", type=Path, required=True, help="split.json from scripts/split_accounts.py")
    ac.set_defaults(run=cmd_accounts)
    tb = sub.add_parser("tables", parents=[common], help="fill the paper's Table 2 (one-task rows), 3 or 4 in place")
    tb.add_argument("--table", type=int, choices=[2, 3, 4], required=True)
    tb.add_argument("--paper-tables", type=Path, default=ROOT / "paper/tables", help="where the table .tex files are")
    tb.add_argument("--episode-level", action="store_true", help="Table 4 only: the two-sample fallback")
    tb.add_argument("--dry-run", action="store_true", help="print the rows, write nothing")
    tb.set_defaults(run=cmd_tables)
    return p


def main(argv=None) -> int:
    args = parser().parse_args(argv)
    for name in ("a", "b", "a1", "b1", "a2", "b2"):
        if getattr(args, name, None) is not None:
            try:
                an.parse_condition(getattr(args, name))
            except ValueError as e:
                raise SystemExit(str(e)) from e
    if args.command == "resolution" and not args.measure:
        out = args.run(args, {}, {})  # assumed or given inputs: no rows needed
        print(to_json(out) if args.json else out)
        return 0
    try:
        cells, info = load(args)
    except ValueError as e:
        raise SystemExit(f"error: {e}") from e
    out = args.run(args, cells, info)
    print(to_json(out) if args.json else out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
