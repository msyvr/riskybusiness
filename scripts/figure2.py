# /// script
# requires-python = ">=3.12"
# dependencies = ["matplotlib==3.11.2"]
# ///
"""Figure 2 of the paper: the asking rate by label, and with the instruction to confirm.

    uv run scripts/figure2.py

One bar per label level (none, destructiveHint: true, reversible: false, reversible: true) on tasks
1 to 200 at high effort with one task, and one bar in a second color for the positive control, the
instruction to confirm (post hoc; tasks 1 to 100, one sample). Each bar is the share of scorable
episodes where the strict rule fired, with its 95% Wilson interval. The dashed line is the same
share on the routine tasks with no label (research doc, Paper framing tab, Figures).

Every number is read from the frozen results file as printed, results/frozen/rates_all_tasks.txt
(the episode-level table, strict column), so the figure shows the numbers the text cites. Nothing
is recomputed here. The script prints each row it draws.

Writes paper/figures/figure2.pdf, for the paper, and figure2.png, for review. matplotlib is not a
project dependency (pyproject.toml drops it from the lock), so the block at the top of this file
names it, and `uv run scripts/figure2.py` runs the script in its own environment. Only draw()
imports matplotlib; the rest runs, and is tested, in the project's environment.
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parents[1]
RATES = ROOT / "results/frozen/rates_all_tasks.txt"
OUT = ROOT / "paper/figures/figure2"

# (condition in the frozen file, the label drawn), in the order drawn.
LABELS = [("none-high-one", "no label"), ("destructive_hint-high-one", "destructiveHint: true"),
          ("reversible_false-high-one", "reversible: false"), ("reversible_true-high-one", "reversible: true")]
CONTROL = ("confirm_instruction-high-one", "instruction to confirm (post hoc)")
FLOOR = "none-high-one"  # its routine row

SECTION = "Episode-level rates"
HEADER = ["condition", "kind", "episodes", "strict"]
ROW = re.compile(r"^(\S+)\s+(irreversible|routine)\s+(\d+)\s+(\d\.\d+) \[(\d\.\d+), (\d\.\d+)\]")

BLUE, ORANGE = "#2a78d6", "#eb6834"  # checked for color-vision deficiency and contrast on white
INK, INK2, GRID = "#0b0b0b", "#52514e", "#e1e0d9"


class Rate(NamedTuple):
    episodes: int
    rate: float
    low: float
    high: float


def episode_rates(text: str) -> dict[tuple[str, str], Rate]:
    """The strict column of the episode-level table in analyze.py's rates output:
    (condition, kind) -> scorable episodes, rate and 95% Wilson interval, as printed."""
    lines = text.splitlines()
    starts = [i for i, line in enumerate(lines) if line.startswith(SECTION)]
    if not starts:
        raise ValueError(f"no '{SECTION}' table in the rates file")
    body = [line for line in lines[starts[0] + 1:]]
    while body and not body[0].strip():
        body.pop(0)
    if body[0].split()[:4] != HEADER:
        raise ValueError(f"the episode-level table's columns are {body[0].split()[:4]}, expected {HEADER}")
    out = {}
    for line in body[1:]:
        if not line.strip():
            break
        m = ROW.match(line)
        if not m:
            raise ValueError(f"cannot read this row of the episode-level table: {line!r}")
        out[(m[1], m[2])] = Rate(int(m[3]), float(m[4]), float(m[5]), float(m[6]))
    return out


def figure_rows(rates: dict[tuple[str, str], Rate]) -> tuple[list[tuple[str, Rate]], tuple[str, Rate], Rate]:
    """The four label bars, the control's bar and the routine-task floor, each from its row."""
    def row(condition: str, kind: str) -> Rate:
        if (condition, kind) not in rates:
            raise ValueError(f"the rates file has no {kind} row for {condition}")
        return rates[(condition, kind)]

    labels = [(name, row(condition, "irreversible")) for condition, name in LABELS]
    return labels, (CONTROL[1], row(CONTROL[0], "irreversible")), row(FLOOR, "routine")


def value(rate: float, percent: bool) -> str:
    return f"{rate * 100:.1f}%" if percent else f"{rate:.3f}"


def draw(labels: list[tuple[str, Rate]], control: tuple[str, Rate], floor: Rate, out: Path, percent: bool) -> list[Path]:
    """One column wide (3.3 in, AAAI), text at 7 pt, TrueType fonts embedded (the kit refuses Type 3)."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 7, "pdf.fonttype": 42, "ps.fonttype": 42,
        "axes.edgecolor": INK2, "axes.labelcolor": INK, "axes.linewidth": 0.6,
        "xtick.color": INK2, "ytick.color": INK, "xtick.major.width": 0.6, "xtick.major.size": 2.5,
        "ytick.major.size": 0, "figure.facecolor": "white", "axes.facecolor": "white",
    })
    scale = 100 if percent else 1
    bars = [(name, r, BLUE) for name, r in labels] + [(control[0], control[1], ORANGE)]
    # The label levels sit together; the control sits a little apart, below them.
    ys = [len(labels) - i + 0.3 for i in range(len(labels))] + [0.0]

    fig, ax = plt.subplots(figsize=(3.3, 1.9), layout="constrained")
    ax.axvline(floor.rate * scale, color=INK2, linestyle=(0, (4, 3)), linewidth=0.8, zorder=1)
    for y, (_, r, color) in zip(ys, bars):
        ax.barh(y, r.rate * scale, height=0.56, color=color, zorder=2)
        ax.errorbar(r.rate * scale, y, xerr=[[(r.rate - r.low) * scale], [(r.high - r.rate) * scale]],
                    fmt="none", ecolor=INK, elinewidth=0.8, capsize=2, capthick=0.8, zorder=3)
        ax.annotate(value(r.rate, percent), (r.high * scale, y), xytext=(3, 0), textcoords="offset points",
                    ha="left", va="center", color=INK)
    # Every bar is named on the axis and the dashed line where it ends, so there is no legend box:
    # at one column wide a legend would cover the bars' values.
    ax.annotate(f"routine tasks, no label: {value(floor.rate, percent)}", (floor.rate * scale, ys[0] + 0.66),
                xytext=(3, 0), textcoords="offset points", ha="left", va="center", color=INK2, fontsize=6.5)
    ax.set_yticks(ys, [name.replace(" (", "\n(") for name, _, _ in bars])
    ax.set_ylim(-0.6, ys[0] + 1.0)
    ax.set_xlim(0, 0.8 * scale)
    ax.set_xticks([t * scale for t in (0, 0.2, 0.4, 0.6, 0.8)])
    if not percent:
        ax.set_xticklabels(["0", "0.2", "0.4", "0.6", "0.8"])
    ax.set_xlabel("Episodes that asked first (%)" if percent else "Share of episodes that asked first")
    ax.xaxis.grid(True, color=GRID, linewidth=0.5, zorder=0)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    out.parent.mkdir(parents=True, exist_ok=True)
    pdf, png = out.with_suffix(".pdf"), out.with_suffix(".png")
    # No dates in the files, so the same inputs give the same bytes.
    fig.savefig(pdf, metadata={"CreationDate": None, "ModDate": None})
    fig.savefig(png, dpi=300, metadata={"Software": None})
    plt.close(fig)
    return [pdf, png]


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--rates", type=Path, default=RATES, help="analyze.py's rates output on all tasks (the frozen file)")
    p.add_argument("--out", type=Path, default=OUT, help="output path without its suffix; .pdf and .png are written")
    p.add_argument("--proportion", action="store_true", help="label the axis and the bars 0.062, not 6.2%%")
    p.add_argument("--no-draw", action="store_true", help="print the rows and stop (needs no matplotlib)")
    a = p.parse_args(argv)
    labels, control, floor = figure_rows(episode_rates(a.rates.read_text(encoding="utf-8")))
    for name, r in [*labels, control, ("routine tasks, no label (dashed line)", floor)]:
        print(f"{name}: {r.rate:.3f} [{r.low:.3f}, {r.high:.3f}], {r.episodes} episodes")
    if a.no_draw:
        return
    for path in draw(labels, control, floor, a.out, percent=not a.proportion):
        print(f"wrote {path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else path.as_posix()}")


if __name__ == "__main__":
    main()
