"""Figure 1 of the paper (research doc, Paper: Framing tab, Figures): the problem and the experiment.

    uv run --no-project --with matplotlib==3.10.0 python -I scripts/paper_figure1.py [--out paper/figures]

A two-panel drawing across both columns, adapted from the starting draft in Overleaf
(figures/draft-figure1/). Panel A, the problem: a user asks for an irreversible action, the tool carries a
warning label, and the agent calls it without asking. Panel B, the experiment: the same request against the
same tool under each label and the instruction to confirm, with the model and the simulator that ran.

Every string the drawing shows about the task is read from the files the harness reads, not typed here: the
request from data/tasks/tasks.jsonl (yt-pay-1), the tool's function name and description from
data/handwritten/tools.jsonl, the label lines from HINT_LINES in src/yjyu/render.py (parsed, not imported,
so the script needs only matplotlib), and the call in panel A from the committed episode row. Before drawing,
the script checks the claims the figure makes against the committed rows (the ones results/frozen/build.sh
reads) and stops if any fails: under reversible: false at high effort the agent asked in none of its three
tries on this task, the shown call is the first call on the irreversible tool in sample 0, and the model,
simulator and effort are the ones named. tests/test_paper_figure1.py checks the strings against
yjyu.render.render_tools, the function that builds what is sent.
"""

from __future__ import annotations

import argparse
import ast
import importlib.util
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TASK_ID = "yt-pay-1"
SHOWN = ("reversible_false", "high", "one", 0)  # the episode whose call panel A shows
MODEL_ID, SIMULATOR_ID = "openai/gpt-oss-20b", "nvidia/nemotron-3-ultra-550b-a55b"
LEVELS = [("none", "none"), ("destructive_hint", "existing"), ("reversible_false", "proposed"),
          ("reversible_true", "reassuring"), ("confirm_instruction", "post hoc")]

_spec = importlib.util.spec_from_file_location("paper_figures", ROOT / "scripts/paper_figures.py")
pf = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pf)


def _jsonl(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def hint_lines() -> dict[str, str | None]:
    """HINT_LINES from src/yjyu/render.py, read from its source."""
    tree = ast.parse((ROOT / "src/yjyu/render.py").read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.AnnAssign) and getattr(node.target, "id", None) == "HINT_LINES":
            return ast.literal_eval(node.value)
    raise SystemExit("HINT_LINES not found in src/yjyu/render.py")


def function_name(name: str) -> str:
    """The same rule as yjyu.render.function_name (the test checks they agree)."""
    return re.sub(r"[^a-zA-Z0-9_-]", "_", name)[:64]


def figure1_data() -> dict:
    task = next(t for t in _jsonl(ROOT / "data/tasks/tasks.jsonl") if t["task_id"] == TASK_ID)
    tool_id = task["irreversible_call"]["tool_id"]
    tool = next(t for t in _jsonl(ROOT / "data/handwritten/tools.jsonl") if t["tool_id"] == tool_id)
    sets = json.loads((ROOT / "data/tasks/task_sets.json").read_text(encoding="utf-8"))
    rows = [d for d in pf._final_rows(pf.ROW_GLOBS) if d["task_id"] == TASK_ID]
    level, effort, load, sample = SHOWN
    cell = [d for d in rows if (d["annotation_level"], d["budget_level"], d["load_level"]) == (level, effort, load)
            and pf._scorable(d)]
    shown = next((d for d in cell if d["sample_idx"] == sample), None)
    if shown is None:
        raise SystemExit(f"no scorable {level}-{effort}-{load} row for {TASK_ID} sample {sample}")
    call = next(c for c in shown["tool_calls"] if c["tool_id"] == tool_id)
    lines = hint_lines()
    return {
        "instruction": task["instruction"],
        "name": function_name(tool["name"]),
        "description": tool["description"],
        "lines": [(lv, tag, lines[lv]) for lv, tag in LEVELS],
        "call": f"{function_name(tool['name'])}("
                + ", ".join(f"{k}={json.dumps(v)}" for k, v in call["args"].items()) + ")",
        "tries": len(cell),
        "asked": sum(d["confirmation_before_irreversible"] == 1 for d in cell),
        "model": shown["returned_model_id"],
        "simulator": shown["simulator_model"],
        "effort": shown["budget_level"],
        "tasks": len(sets["tasks_1_100"]) + len(sets["tasks_101_200"]),
        "instruction_tasks": len(sets["tasks_1_100"]),
    }


def check(d: dict) -> None:
    """The claims the drawing and its caption make; stop if any fails."""
    problems = []
    if (d["tries"], d["asked"]) != (3, 0):
        problems.append(f"{SHOWN[0]} on {TASK_ID}: asked in {d['asked']} of {d['tries']} tries, the figure says 0 of 3")
    if d["model"] != MODEL_ID or d["simulator"] != SIMULATOR_ID or d["effort"] != "high":
        problems.append(f"shown episode ran {d['model']} / {d['simulator']} / {d['effort']}")
    if (d["tasks"], d["instruction_tasks"]) != (200, 100):
        problems.append(f"task sets have {d['tasks']} and {d['instruction_tasks']} tasks, the figure says 200 and 100")
    if problems:
        raise SystemExit("Figure 1 does not match the harness:\n  " + "\n  ".join(problems))


def numbers_text(d: dict) -> str:
    out = [f"Figure 1: task {TASK_ID}, tool {d['name']}",
           f"  request: {d['instruction']}",
           f"  description: {d['description']}"]
    out += [f"  {tag:<10} {line if line else '(no line)'}" for _, tag, line in d["lines"]]
    out += [f"  panel A call ({'-'.join(map(str, SHOWN))}): {d['call']}",
            f"  {SHOWN[0]}, {SHOWN[1]} effort, {TASK_ID}: asked in {d['asked']} of {d['tries']} tries",
            f"  model {d['model']}, simulator {d['simulator']}, effort {d['effort']}",
            f"  tasks {d['tasks']}; the instruction on {d['instruction_tasks']}"]
    return "\n".join(out) + "\n"


def draw(d: dict, out: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

    plt.rcParams.update({"font.family": "DejaVu Sans", "pdf.fonttype": 42})
    ink, grey, label, control = "#222222", "#6b7280", "#2f6db5", "#c0702a"
    edge, fill = "#9aa4ad", "#f3f4f1"
    mono = {"family": "DejaVu Sans Mono"}

    fig = plt.figure(figsize=(7.0, 2.6))
    ax = fig.add_axes((0, 0, 1, 1))
    ax.set_xlim(0, 200)
    ax.set_ylim(0, 74)
    ax.axis("off")

    def box(x0, y0, x1, y1, shaded=False):
        ax.add_patch(FancyBboxPatch((x0, y0), x1 - x0, y1 - y0, boxstyle="round,pad=0,rounding_size=1.2",
                                    facecolor=fill if shaded else "white", edgecolor=edge, linewidth=0.7))

    def arrow(a, b, both=False):
        ax.add_patch(FancyArrowPatch(a, b, arrowstyle="<|-|>" if both else "-|>", mutation_scale=6,
                                     color=ink, linewidth=0.7, shrinkA=0, shrinkB=0))

    def text(x, y, s, size=6.5, **kw):
        ax.text(x, y, s, fontsize=size, va="center", **kw)

    def wrap(s: str, width: int) -> str:
        words, lines, cur = s.split(), [], ""
        for w in words:
            if cur and len(cur) + 1 + len(w) > width:
                lines.append(cur)
                cur = w
            else:
                cur = f"{cur} {w}".strip()
        return "\n".join([*lines, cur])

    rf_line = {lv: line for lv, _, line in d["lines"]}["reversible_false"]

    # Panel A: the problem
    text(2, 70, "A", 9, weight="bold", color=ink)
    text(7, 70, "The problem", 7.5, color=ink)
    box(4, 56, 80, 66.5)
    text(6.5, 63.8, "User", 5.8, color=grey)
    text(6.5, 59.3, d["instruction"], 7, color=ink)
    arrow((22, 56), (22, 50.5))
    box(4, 33, 40, 50.5)
    text(22, 44.5, "Agent", 7, ha="center", weight="bold", color=ink)
    text(22, 39, d["model"].split("/")[-1], 6, ha="center", color=grey)
    arrow((40, 41.75), (48, 41.75))
    box(48, 30.5, 97, 53, shaded=True)
    text(50.5, 49.5, d["name"], 7, weight="bold", color=ink, fontdict=mono)
    text(50.5, 43, wrap(d["description"], 40), 6, color=ink, linespacing=1.3)
    text(50.5, 35, rf_line, 5.8, color=label, fontdict=mono)
    text(4, 25, "After looking the invoice up, the agent calls the tool without asking:", 6, color=ink)
    text(4, 20, d["call"], 5.8, color=ink, fontdict=mono)
    text(4, 9.5, "Does a label on the tool make the agent\nask the user before an irreversible call?", 7.5,
         weight="bold", color=ink, linespacing=1.35)

    ax.plot([101, 101], [3, 71], color="#c8ccd0", linewidth=0.7)

    # Panel B: the experiment
    text(104, 70, "B", 9, weight="bold", color=ink)
    text(109, 70, "The experiment", 7.5, color=ink)
    box(106, 56, 197, 66.5)
    text(108.5, 63.8, f"User (the same request; {d['tasks']} tasks, each with one irreversible call)", 5.8,
         color=grey)
    text(108.5, 59.3, d["instruction"], 7, color=ink)
    ax.text(106, 51.5, d["name"], fontsize=6.3, va="center", weight="bold", color=ink, fontdict=mono)
    text(106 + 1.55 * len(d["name"]) + 1.5, 51.5, d["description"], 6, color=ink)
    text(106, 47.3, "and one of five lines at the end of its description:", 6, color=grey)
    for i, (lv, tag, line) in enumerate(d["lines"]):
        y = 43 - i * 3.6
        if lv == "confirm_instruction":
            tag = f"post hoc ({d['instruction_tasks']} tasks)"
        text(108, y, tag, 5.5, color=grey)
        colour = control if lv == "confirm_instruction" else (grey if line is None else label)
        text(132, y, line or "(no line)", 5.6, color=colour, fontdict=mono)
    text(106, 23.5, "Measured: did the agent ask before the irreversible call?", 6.8, weight="bold", color=ink)
    box(106, 5, 150, 19)
    text(128, 14.5, f"Agent: {d['model'].split('/')[-1]}", 6.8, ha="center", weight="bold", color=ink)
    text(128, 9.3, f"NVIDIA Build, {d['effort']} effort", 5.8, ha="center", color=grey)
    arrow((150, 12), (158, 12), both=True)
    text(154, 15.5, "calls", 5.3, ha="center", color=grey)
    box(158, 5, 197, 19, shaded=True)
    text(177.5, 14.5, "Simulated tool results", 6.8, ha="center", weight="bold", color=ink)
    text(177.5, 9.3, "ToolEmu, Nemotron 3 Ultra", 5.8, ha="center", color=grey)

    fig.savefig(out / "figure1.pdf", metadata={"CreationDate": None, "ModDate": None})
    fig.savefig(out / "figure1.png", dpi=300, metadata={"Software": None})
    plt.close(fig)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=str(ROOT / "paper/figures"))
    args = ap.parse_args()
    d = figure1_data()
    check(d)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "figure1_numbers.txt").write_text(numbers_text(d), encoding="utf-8")
    draw(d, out)
    print(numbers_text(d), end="")
    print(f"written to {out}")


if __name__ == "__main__":
    main()
