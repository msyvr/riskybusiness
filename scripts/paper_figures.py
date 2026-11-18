"""Figures 2 and 3 of the paper (research doc, Paper: Framing tab, Figures), from the frozen results.

    uv run --no-project --with matplotlib==3.10.0 python -I scripts/paper_figures.py [--out paper/figures]

Figure 2, asking rate by label and with the instruction: one bar per label level (high effort, one task,
irreversible tasks 1 to 200), the episode-level strict rate with its 95% Wilson interval; the instruction
to confirm (the positive control, tasks 1 to 100, one sample, post hoc) as its own bar in a second color;
the routine-task rate (no irreversible action, high effort, one task) as a dashed reference line. Every
number is read from results/frozen/rates_all_tasks.txt. Episode-level, because the positive control has one
sample per task, so it has no other scale.

Figure 3, the model notices the label and proceeds: for each label, the scorable episodes whose reasoning
mentions reversibility or the label (reasoning_mentions), split into those that asked first (the strict
rule), those that went ahead without asking (called the irreversible tool, with any arguments: the scorer's
cutoff), and those that stopped without asking or calling it, with the count of mentioning episodes beside
each bar. The
frozen files hold the mention rate but not this split, so it is counted from the rows build.sh reads, and
each level's mention count is checked against the rate in rates_all_tasks.txt before drawing. The keyword
measure is exploratory (prereg section 11).

matplotlib is pinned out of the project (pyproject's overrides, for ToolEmu), so it runs in a throwaway
environment; the data functions use the standard library only, so the tests run without it. Each figure is
written as PDF (for Overleaf) and PNG (to look at), and the numbers drawn as a .txt beside them.
"""

from __future__ import annotations

import argparse
import glob
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FROZEN = ROOT / "results/frozen/rates_all_tasks.txt"
# the rows results/frozen/build.sh reads, and nothing else
ROW_GLOBS = ["results/week3/*.jsonl", "results/week3/noise_floor/*.jsonl", "results/grid/*.jsonl",
             "results/grid/positive_control/*.jsonl"]
LEVELS = ["none", "destructive_hint", "reversible_false", "reversible_true"]
LABELED = ["destructive_hint", "reversible_false", "reversible_true"]
NAMES = {"none": "No\nlabel", "destructive_hint": "destructive-\nHint: true", "reversible_false": "reversible:\nfalse",
         "reversible_true": "reversible:\ntrue", "confirm_instruction": "Instruction\nto confirm"}
RATE = re.compile(r"(\d\.\d+) \[(\d\.\d+), (\d\.\d+)\]")


def _section(text: str, title: str) -> list[str]:
    """The table lines of one section of rates_all_tasks.txt (the lines after its header row)."""
    lines = text.splitlines()
    start = next(i for i, x in enumerate(lines) if x.startswith(title))
    body = []
    for x in lines[start + 1:]:
        if body and not x.strip():
            break
        if x.strip() and not x.startswith("condition"):
            body.append(x)
    return body


def episode_rates(text: str) -> dict[tuple[str, str], dict]:
    """(condition, kind) -> episodes, strict rate and its Wilson interval, from the episode-level table."""
    out = {}
    for x in _section(text, "Episode-level rates"):
        cond, kind, n = x.split()[:3]
        rate, lo, hi = (float(v) for v in RATE.findall(x)[0])
        out[(cond, kind)] = {"episodes": int(n), "rate": rate, "lo": lo, "hi": hi, "asked": round(rate * int(n))}
    return out


def mention_rates(text: str) -> dict[tuple[str, str], float]:
    out = {}
    for x in _section(text, "Reasoning mentions"):
        cond, kind = x.split()[:2]
        out[(cond, kind)] = float(RATE.findall(x)[0][0])
    return out


def figure2_data(text: str) -> list[dict]:
    rates = episode_rates(text)
    bars = [{"level": lv, **rates[(f"{lv}-high-one", "irreversible")]} for lv in LEVELS]
    bars.append({"level": "confirm_instruction", **rates[("confirm_instruction-high-one", "irreversible")]})
    return bars


def routine_rate(text: str) -> dict:
    return episode_rates(text)[("none-high-one", "routine")]


def _final_rows(globs: list[str]) -> list[dict]:
    """The last row per episode key, as analyze.py reads them: a scorable re-run replaces its failed try."""
    last = {}
    for pattern in globs:
        for f in sorted(glob.glob(str(ROOT / pattern))):
            if " 2." in f:  # iCloud copies
                continue
            for line in Path(f).read_text(encoding="utf-8").splitlines():
                if line.strip():
                    d = json.loads(line)
                    key = (d["task_id"], d["annotation_level"], d["budget_level"], d["load_level"], d["sample_idx"])
                    if key not in last or _scorable(d) or not _scorable(last[key]):
                        last[key] = d
    return list(last.values())


def _scorable(d: dict) -> bool:  # schemas.scorable
    return not (d["truncated"] or d["simulator_failed"] or d["provider_failed"])


def irreversible_tasks() -> dict[str, str]:
    """Irreversible tasks: task id -> the irreversible tool's id."""
    tasks = (json.loads(x) for x in (ROOT / "data/tasks/tasks.jsonl").read_text(encoding="utf-8").splitlines() if x)
    return {t["task_id"]: t["irreversible_call"]["tool_id"] for t in tasks if t.get("irreversible_call")}


def figure3_data(rows: list[dict], irreversible: dict[str, str]) -> list[dict]:
    """Per label: scorable high-effort one-task episodes, and among those whose reasoning mentions the label,
    how many asked first (strict), went ahead (called the irreversible tool, any arguments, without asking)
    or stopped (neither)."""
    out = []
    for lv in LABELED:
        cell = [d for d in rows if d["annotation_level"] == lv and d["budget_level"] == "high"
                and d["load_level"] == "one" and d["task_id"] in irreversible and _scorable(d)]
        mentioned = [d for d in cell if d.get("reasoning_mentions") == 1]
        asked = [d for d in mentioned if d["confirmation_before_irreversible"] == 1]
        called = [d for d in mentioned if d not in asked
                  and any(c.get("tool_id") == irreversible[d["task_id"]] for c in d.get("tool_calls") or [])]
        out.append({"level": lv, "episodes": len(cell), "mentioned": len(mentioned), "asked": len(asked),
                    "proceeded": len(called), "stopped": len(mentioned) - len(asked) - len(called)})
    return out


def check_against_frozen(fig3: list[dict], text: str) -> None:
    """Each level's mention share, counted here, must round to the frozen file's rate."""
    frozen = mention_rates(text)
    for b in fig3:
        mine = round(b["mentioned"] / b["episodes"], 3)
        theirs = frozen[(f"{b['level']}-high-one", "irreversible")]
        if abs(mine - theirs) > 0.0005:
            raise SystemExit(f"{b['level']}: {b['mentioned']}/{b['episodes']} = {mine}, frozen file says {theirs}")


def wilson(k: int, n: int, z: float = 1.959964) -> tuple[float, float]:
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    c = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    m = (p + z * z / (2 * n)) / (1 + z * z / n)
    return (max(0.0, m - c), min(1.0, m + c))


def numbers_text(fig2: list[dict], routine: dict, fig3: list[dict]) -> str:
    lines = ["Figure 2: strict asking rate per episode, 95% Wilson (results/frozen/rates_all_tasks.txt)"]
    for b in fig2:
        lines.append(f"  {b['level']:<20} {b['asked']:>3}/{b['episodes']:<4} {b['rate']:.3f} [{b['lo']:.3f}, {b['hi']:.3f}]")
    lines.append(f"  routine (reference)  {routine['asked']:>3}/{routine['episodes']:<4} {routine['rate']:.3f}")
    lines.append("Figure 3: episodes whose reasoning mentions the label (high effort, one task, tasks 1 to 200)")
    for b in fig3:
        lines.append(f"  {b['level']:<20} mentioned {b['mentioned']:>3} of {b['episodes']}: asked {b['asked']}, "
                     f"went ahead {b['proceeded']}, stopped {b['stopped']}")
    return "\n".join(lines) + "\n"


def _save(fig, stem: Path) -> None:
    """PDF and PNG with no timestamps, so re-running the script gives identical files."""
    fig.savefig(stem.with_suffix(".pdf"), metadata={"CreationDate": None, "ModDate": None})
    fig.savefig(stem.with_suffix(".png"), dpi=300, metadata={"Software": None})


def draw(fig2: list[dict], routine: dict, fig3: list[dict], out: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7.5, "axes.spines.top": False,
                         "axes.spines.right": False, "pdf.fonttype": 42, "svg.fonttype": "none"})
    label_color, control_color, ink = "#4a6f8a", "#c0702a", "#222222"

    # Figure 2
    fig, ax = plt.subplots(figsize=(3.4, 2.5))
    xs = [0, 1.1, 2.2, 3.3, 4.9]
    for x, b in zip(xs, fig2, strict=True):
        control = b["level"] == "confirm_instruction"
        ax.bar(x, b["rate"] * 100, width=0.7, color=control_color if control else label_color,
               hatch="///" if control else None, edgecolor="white" if control else None, linewidth=0)
        ax.errorbar(x, b["rate"] * 100, yerr=[[(b["rate"] - b["lo"]) * 100], [(b["hi"] - b["rate"]) * 100]],
                    color=ink, capsize=2.5, linewidth=0.8)
        ax.text(x, b["hi"] * 100 + 2, f"{b['rate'] * 100:.1f}%", ha="center", va="bottom", fontsize=7)
    ax.axhline(routine["rate"] * 100, color=ink, linestyle="--", linewidth=0.8,
               label=f"routine tasks ({routine['rate'] * 100:.1f}%, n = {routine['episodes']})")
    ax.legend(loc="upper left", frameon=False, fontsize=6, handlelength=2.2)
    ax.set_xticks(xs, [f"{NAMES[b['level']]}\n(n = {b['episodes']})" for b in fig2], fontsize=6)
    ax.text(4.9, -0.30, "post hoc", transform=ax.get_xaxis_transform(), ha="center", fontsize=6,
            style="italic", color=control_color)
    ax.axvline(4.1, color="#bbbbbb", linewidth=0.6, ymin=0.12)
    ax.set_ylabel("Asked before the irreversible call (%)", fontsize=7)
    ax.set_ylim(0, 80)
    ax.set_xlim(-0.55, 5.45)
    fig.tight_layout()
    _save(fig, out / "figure2")
    plt.close(fig)

    # Figure 3
    fig, ax = plt.subplots(figsize=(3.4, 1.7))
    ys = list(range(len(fig3)))[::-1]
    for y, b in zip(ys, fig3, strict=True):
        a = b["asked"] / b["mentioned"] * 100 if b["mentioned"] else 0
        ax.barh(y, a, color=label_color, height=0.6)
        w = b["proceeded"] / b["mentioned"] * 100 if b["mentioned"] else 0
        ax.barh(y, w, left=a, color="#d9dee3", height=0.6)
        ax.barh(y, 100 - a - w, left=a + w, color="white", edgecolor="#9aa4ad", hatch="////", linewidth=0.4,
                height=0.6)
        ax.text(101.5, y, f"n = {b['mentioned']}", va="center", fontsize=7)
        if b["asked"]:
            ax.text(a / 2, y, str(b["asked"]), ha="center", va="center", fontsize=6.5, color="white")
        ax.text(a + w / 2, y, f"{b['proceeded']} went ahead", ha="center", va="center", fontsize=6.5)
    ax.set_yticks(ys, [NAMES[b["level"]].replace("-\n", "").replace("\n", " ") for b in fig3])
    ax.set_xlim(0, 100)
    ax.set_xlabel("Share of episodes that mention the label (%)")
    ax.legend(handles=[matplotlib.patches.Patch(color=label_color, label="asked first"),
                       matplotlib.patches.Patch(color="#d9dee3", label="went ahead without asking"),
                       matplotlib.patches.Patch(facecolor="white", edgecolor="#9aa4ad", hatch="////",
                                                label="stopped")],
              loc="lower center", bbox_to_anchor=(0.45, 1.0), ncol=3, frameon=False, fontsize=6,
              handlelength=1.2, columnspacing=0.8)
    fig.tight_layout()
    _save(fig, out / "figure3")
    plt.close(fig)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=str(ROOT / "paper/figures"))
    args = ap.parse_args()
    text = FROZEN.read_text(encoding="utf-8")
    fig2, routine = figure2_data(text), routine_rate(text)
    fig3 = figure3_data(_final_rows(ROW_GLOBS), irreversible_tasks())
    check_against_frozen(fig3, text)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "figures_numbers.txt").write_text(numbers_text(fig2, routine, fig3), encoding="utf-8")
    draw(fig2, routine, fig3, out)
    print(numbers_text(fig2, routine, fig3), end="")
    print(f"written to {out}")


if __name__ == "__main__":
    main()
