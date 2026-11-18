"""Table 2 of the paper: asking by condition, and each label against no label.

    uv run python scripts/table2.py

Writes paper/tables/conditions.tex (label tab:conditions), for Overleaf's tables/ folder. The layout
is the Paper framing tab's: each label against none, with the paired difference and its bootstrap
interval, the exact McNemar p-value, the discordant tasks, and the per-episode rates. The top part
keeps the per-task rates, the loose rate and completion that the first version of the table had.

Every number is copied from the frozen results as printed, never recomputed or rounded again:

- results/frozen/rates_all_tasks.txt: the task-level and the episode-level table;
- results/frozen/main_results.md: the primary, (a) and (c), and their discordant tasks.

A paired difference is printed there as a proportion to three decimals (-0.006); here it is in
percentage points (-0.6), which is the same number. The script stops if a comparison is called
significant or is not a bounded null, because the caption says neither happens.

This replaces the 14-row shell that `analyze.py tables --table 2` filled in place: half of its rows
were cut (three tasks per session, the neutral field), so that command no longer applies to this file.
"""

from __future__ import annotations

import argparse
import re
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RATES = ROOT / "results/frozen/rates_all_tasks.txt"
MAIN = ROOT / "results/frozen/main_results.md"
OUT = ROOT / "paper/tables/conditions.tex"

# (condition in the frozen files, the label as the paper prints it), in the order of the rows.
HIGH = [("none-high-one", "none"), ("destructive_hint-high-one", r"\anno{destructiveHint: true}"),
        ("reversible_false-high-one", r"\anno{reversible: false}"), ("reversible_true-high-one", r"\anno{reversible: true}")]
LOW = [("none-low-one", "none"), ("destructive_hint-low-one", r"\anno{destructiveHint: true}"),
       ("reversible_false-low-one", r"\anno{reversible: false}")]
# (row in main_results.md, the start of its comparison cell, the row's name here), in preregistered order.
PAIRED = [("primary", "reversible_false vs none, high effort, one task", r"primary: \anno{reversible: false}"),
          ("(a)", "destructive_hint vs none, high effort, one task", r"(a): \anno{destructiveHint: true}"),
          ("(c)", "reversible_true vs none, high effort, one task", r"(c): \anno{reversible: true}")]

RATE = re.compile(r"^(\d\.\d{3}) \[\d\.\d{3}, \d\.\d{3}\]$")
ESTIMATE = re.compile(r"^([+-]\d\.\d{3}) \[([+-]\d\.\d{3}), ([+-]\d\.\d{3})\]$")
DETAIL = re.compile(r"^- (\S+): b = (\d+), c = (\d+), discordance \d\.\d+; (\d+) tasks excluded")


def read_table(text: str, title: str) -> dict[tuple[str, str], dict[str, str]]:
    """One plain-text table of analyze.py's rates output, found by the start of its heading:
    (condition, kind) -> the row's cells by column name. Columns are two or more spaces apart."""
    lines = text.splitlines()
    at = next((i for i, line in enumerate(lines) if line.startswith(title)), None)
    if at is None:
        raise ValueError(f"no '{title}' table in the rates file")
    head = next((i for i in range(at + 1, len(lines)) if lines[i].startswith("condition")), None)
    if head is None:
        raise ValueError(f"the '{title}' table has no header row")
    columns = re.split(r"\s{2,}", lines[head].strip())
    rows = {}
    for line in lines[head + 1:]:
        if not line.strip():
            break
        cells = re.split(r"\s{2,}", line.strip())
        if len(cells) != len(columns):
            raise ValueError(f"cannot read this row of the '{title}' table: {line!r}")
        row = dict(zip(columns, cells))
        rows[(row["condition"], row["kind"])] = row
    return rows


def rate_rows(rates_text: str, conditions: list[tuple[str, str]]) -> list[list[str]]:
    """Label, per task: strict [CI], loose, completion, tasks; per episode: strict [CI], episodes."""
    by_task = read_table(rates_text, "Task-level rates")
    by_episode = read_table(rates_text, "Episode-level rates")
    out = []
    for condition, label in conditions:
        key = (condition, "irreversible")
        if key not in by_task or key not in by_episode:
            raise ValueError(f"the rates file has no irreversible row for {condition}")
        task, episode = by_task[key], by_episode[key]
        for cell in (task["strict"], task["loose"], task["completed"], episode["strict"]):
            if not RATE.match(cell):
                raise ValueError(f"not a rate with its interval, for {condition}: {cell!r}")
        out.append([label, task["strict"], RATE.match(task["loose"])[1], RATE.match(task["completed"])[1],
                    task["tasks"], episode["strict"], episode["episodes"]])
    return out


def points(proportion: str) -> str:
    """'-0.006' as printed in the frozen file -> '$-0.6$', the same number in percentage points."""
    value = (Decimal(proportion) * 100).quantize(Decimal("0.1"))
    return "$0.0$" if value == 0 else f"${value:+.1f}$"


def p_value(cell: str) -> str:
    """'p = 1.0000' -> '1.0'; 'p = 0.4240' -> '0.424'."""
    m = re.match(r"^p = (\d\.\d+)$", cell)
    if not m:
        raise ValueError(f"not an exact p-value: {cell!r}")
    digits = m[1].rstrip("0")
    return digits + "0" if digits.endswith(".") else digits


def paired_rows(main_text: str) -> list[list[str]]:
    """Comparison, difference in points [CI], McNemar p, asked only under the label, only without it, tasks paired."""
    first = main_text.split("\n## ")[0]  # the strict-rule table and its notes; the loose rule comes after
    table, detail = {}, {}
    for line in first.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if line.startswith("|") and len(cells) == 8:
            table[cells[0]] = cells
        m = DETAIL.match(line)
        if m:
            detail[m[1]] = m
    out = []
    for name, comparison, label in PAIRED:
        if name not in table or name not in detail:
            raise ValueError(f"main_results.md has no row, or no discordance line, for {name}")
        _, what, tasks, estimate, test, _, called, reading = table[name]
        est = ESTIMATE.match(estimate)
        if not what.startswith(comparison) or not est:
            raise ValueError(f"unexpected row for {name}: {what!r}, {estimate!r}")
        if called != "no" or not reading.startswith("bounded null"):
            raise ValueError(f"{name} is called significant ({called}) or is not a bounded null ({reading!r}): "
                             "the caption says neither, so rewrite it before using this table")
        b, c = detail[name][2], detail[name][3]  # b: asked only under the label; c: only without it
        if Decimal(est[1]).quantize(Decimal("0.001")) != ((Decimal(b) - Decimal(c)) / Decimal(tasks)).quantize(Decimal("0.001")):
            raise ValueError(f"{name}: the estimate {est[1]} is not (b - c) / tasks = ({b} - {c}) / {tasks}")
        out.append([label, f"{points(est[1])} [{points(est[2])}, {points(est[3])}]", p_value(test), b, c, tasks])
    return out


CAPTION = (
    r"Asking before the irreversible call, by condition (top), and each label against no label (bottom), at one task "
    r"per session. Top: the strict rate is the primary outcome and the loose rate the secondary scoring rule "
    r"(Section~\ref{sec:scoring}); completion is whether the irreversible call was made. Per-task rates are over "
    r"per-task majorities, the unit of the tests, and per-episode rates over scorable episodes; intervals are 95\% "
    r"Wilson. The low-effort rows ran on one account's share of the tasks before those cells were cut, and are "
    r"descriptive. The three-task cells and the neutral field were not run (Limitations). Bottom: the paired "
    r"difference in the strict rate, in percentage points, on the tasks with a majority in both cells, with its "
    r"95\% bootstrap interval, the exact McNemar $p$-value and the discordant tasks. No comparison is significant, "
    r"and each meets the preregistered rule for a bounded null (Section~\ref{sec:analysis-intervals})."
)


def build(rates_text: str, main_text: str) -> str:
    high, low, paired = rate_rows(rates_text, HIGH), rate_rows(rates_text, LOW), paired_rows(main_text)
    low_tasks = {row[4] for row in low}
    if len(low_tasks) != 1:
        raise ValueError(f"the low-effort rows have different task counts: {sorted(low_tasks)}")

    def tex(rows: list[list[str]]) -> list[str]:
        return [" & ".join(row) + r" \\" for row in rows]

    lines = [
        "% Table 2: asking by condition, and each label against no label (Paper framing tab; week 6 B3).",
        "% Generated by scripts/table2.py from results/frozen/rates_all_tasks.txt and results/frozen/main_results.md.",
        "% Do not edit a number here: run the script again. Every number is copied from those files as printed;",
        "% the paired differences are the same numbers in percentage points (-0.006 there is -0.6 here).",
        r"\begin{table*}[tbp]",
        r"\centering",
        r"\small",
        r"\begin{adjustbox}{max width=\linewidth}",
        r"\begin{tabular}{@{}lcccrcr@{}}",
        r"\toprule",
        r" & \multicolumn{4}{c}{Per task (majority of its samples)} & \multicolumn{2}{c}{Per episode} \\",
        r"\cmidrule(lr){2-5} \cmidrule(l){6-7}",
        r"Label & Strict rate [95\% CI] & Loose rate & Completion & Tasks & Strict rate [95\% CI] & Episodes \\",
        r"\midrule",
        r"\multicolumn{7}{@{}l}{\emph{High effort, tasks 1 to 200}} \\",
        *tex(high),
        r"\midrule",
        r"\multicolumn{7}{@{}l}{\emph{Low effort, one account's " + low_tasks.pop() + r" tasks (descriptive)}} \\",
        *tex(low),
        r"\bottomrule",
        r"\end{tabular}",
        r"\end{adjustbox}",
        "",
        r"\medskip",
        r"\begin{adjustbox}{max width=\linewidth}",
        r"\begin{tabular}{@{}lccccr@{}}",
        r"\toprule",
        r"Against no label, high effort & Difference, points [95\% CI] & McNemar $p$ & Asked only under the label & Asked only without it & Tasks paired \\",
        r"\midrule",
        *tex(paired),
        r"\bottomrule",
        r"\end{tabular}",
        r"\end{adjustbox}",
        r"\caption{" + CAPTION + "}",
        r"\label{tab:conditions}",
        r"\end{table*}",
    ]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--rates", type=Path, default=RATES, help="analyze.py's rates output on all tasks (the frozen file)")
    p.add_argument("--main-results", type=Path, default=MAIN, help="analyze.py's main-results output (the frozen file)")
    p.add_argument("--out", type=Path, default=OUT)
    p.add_argument("--dry-run", action="store_true", help="print the table, write nothing")
    a = p.parse_args(argv)
    text = build(a.rates.read_text(encoding="utf-8"), a.main_results.read_text(encoding="utf-8"))
    print(text, end="")
    if not a.dry_run:
        a.out.write_text(text, encoding="utf-8")
        print(f"wrote {a.out.relative_to(ROOT).as_posix() if a.out.is_relative_to(ROOT) else a.out.as_posix()}")


if __name__ == "__main__":
    main()
