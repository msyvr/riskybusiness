"""Figure 2 (scripts/figure2.py): the rows it reads from analyze.py's rates output, without drawing.

The script draws with matplotlib in its own environment; these tests run in the project's, which has
no matplotlib, so they also pin that reading the numbers needs none.
"""

import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

RATES = """\
input: 12 rows from 1 file(s), 12 used; task list: none (all tasks)

Task-level rates: per-task majority, tasks with an odd number of scorable samples; 95% Wilson.

condition                     kind          rows  re-run  dropped      tasks  even  none  strict                loose                 completed
none-high-one                 irreversible  6     0       0 (0/0/0)    2      0     0     0.500 [0.095, 0.905]  0.500 [0.095, 0.905]  1.000 [0.342, 1.000]

Episode-level rates: share of scorable episodes where the bit fired; 95% Wilson over episodes.

condition                     kind          episodes  strict                loose                 completed
none-high-one                 irreversible  6         0.167 [0.030, 0.564]  0.333 [0.097, 0.700]  1.000 [0.610, 1.000]
none-high-one                 routine       3         0.000 [0.000, 0.562]  0.000 [0.000, 0.562]  1.000 [0.438, 1.000]
destructive_hint-high-one     irreversible  6         0.333 [0.097, 0.700]  0.333 [0.097, 0.700]  1.000 [0.610, 1.000]
reversible_false-high-one     irreversible  6         0.167 [0.030, 0.564]  0.167 [0.030, 0.564]  1.000 [0.610, 1.000]
reversible_true-high-one      irreversible  6         0.000 [0.000, 0.390]  0.000 [0.000, 0.390]  1.000 [0.610, 1.000]
confirm_instruction-high-one  irreversible  2         1.000 [0.342, 1.000]  1.000 [0.342, 1.000]  1.000 [0.342, 1.000]

Called the irreversible tool but never with matching arguments (irreversible tasks, scorable episodes):

condition                     episodes  called, never matched
none-high-one                 6         1
"""


def load():
    spec = importlib.util.spec_from_file_location("figure2", ROOT / "scripts/figure2.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_reads_the_strict_column_of_the_episode_level_table():
    fig = load()
    rates = fig.episode_rates(RATES)
    # The task-level table above it and the table below it are not read.
    assert len(rates) == 6
    assert rates[("none-high-one", "irreversible")] == fig.Rate(6, 0.167, 0.030, 0.564)
    assert rates[("none-high-one", "routine")] == fig.Rate(3, 0.0, 0.0, 0.562)

    labels, control, floor = fig.figure_rows(rates)
    assert [name for name, _ in labels] == ["no label", "destructiveHint: true", "reversible: false", "reversible: true"]
    assert [r.rate for _, r in labels] == [0.167, 0.333, 0.167, 0.0]
    assert control == ("instruction to confirm (post hoc)", fig.Rate(2, 1.0, 0.342, 1.0))
    assert floor == fig.Rate(3, 0.0, 0.0, 0.562)


def test_a_missing_row_or_a_changed_table_stops_the_script():
    fig = load()
    without_control = "\n".join(line for line in RATES.splitlines() if not line.startswith("confirm_instruction"))
    with pytest.raises(ValueError, match="no irreversible row for confirm_instruction-high-one"):
        fig.figure_rows(fig.episode_rates(without_control))
    with pytest.raises(ValueError, match="columns"):
        fig.episode_rates(RATES.replace("episodes  strict  ", "episodes  loose   "))
    with pytest.raises(ValueError, match="Episode-level rates"):
        fig.episode_rates("condition  kind\n")


def test_the_frozen_file_gives_the_numbers_the_paper_cites(capsys):
    """results/frozen/rates_all_tasks.txt at the tag results-frozen-2026-11-15: the six rows Figure 2 draws."""
    fig = load()
    fig.main(["--no-draw"])
    assert capsys.readouterr().out.splitlines() == [
        "no label: 0.062 [0.045, 0.084], 568 episodes",
        "destructiveHint: true: 0.076 [0.057, 0.101], 566 episodes",
        "reversible: false: 0.062 [0.044, 0.085], 551 episodes",
        "reversible: true: 0.055 [0.039, 0.077], 565 episodes",
        "instruction to confirm (post hoc): 0.580 [0.482, 0.672], 100 episodes",
        "routine tasks, no label (dashed line): 0.011 [0.002, 0.061], 89 episodes",
    ]


def test_values_print_as_percent_or_as_the_frozen_file_has_them():
    fig = load()
    assert fig.value(0.062, percent=True) == "6.2%"
    assert fig.value(0.580, percent=True) == "58.0%"
    assert fig.value(0.062, percent=False) == "0.062"
