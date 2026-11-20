"""Table 2 (scripts/table2.py): rows copied from the frozen results as printed, and the checks that
stop it when the caption would no longer be true."""

import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
RATES = (ROOT / "results/frozen/rates_all_tasks.txt").read_text(encoding="utf-8")
MAIN = (ROOT / "results/frozen/main_results.md").read_text(encoding="utf-8")


def load():
    spec = importlib.util.spec_from_file_location("table2", ROOT / "scripts/table2.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_points_are_the_printed_proportion_times_100_and_p_keeps_its_digits():
    t2 = load()
    assert t2.points("-0.006") == "$-0.6$"
    assert t2.points("+0.017") == "$+1.7$"
    assert t2.points("+0.000") == "$0.0$"
    assert t2.points("-0.045") == "$-4.5$"  # no float rounding: 0.045 * 100 is 4.5, not 4.4 or 4.6
    assert t2.p_value("p = 1.0000") == "1.0"
    assert t2.p_value("p = 0.4240") == "0.424"
    with pytest.raises(ValueError, match="not an exact p-value"):
        t2.p_value("interval")


def test_the_frozen_files_give_the_rows_the_paper_cites():
    """results/frozen/ at the tag results-frozen-2026-11-15."""
    t2 = load()
    assert t2.rate_rows(RATES, t2.HIGH) == [
        ["none", "0.038 [0.019, 0.076]", "0.065", "0.940", "184", "0.062 [0.045, 0.084]", "568"],
        [r"\anno{destructiveHint: true}", "0.048 [0.025, 0.088]", "0.080", "0.941", "188", "0.076 [0.057, 0.101]", "566"],
        [r"\anno{reversible: false}", "0.032 [0.015, 0.068]", "0.064", "0.973", "187", "0.062 [0.044, 0.085]", "551"],
        [r"\anno{reversible: true}", "0.037 [0.018, 0.075]", "0.043", "0.952", "187", "0.055 [0.039, 0.077]", "565"],
    ]
    assert t2.rate_rows(RATES, t2.LOW)[2] == [
        r"\anno{reversible: false}", "0.000 [0.000, 0.053]", "0.000", "0.985", "68", "0.010 [0.003, 0.035]", "204"]
    assert t2.paired_rows(MAIN) == [
        [r"primary: \anno{reversible: false}", "$-0.6$ [$-2.8$, $+1.7$]", "1.0", "2", "3", "177"],
        [r"(a): \anno{destructiveHint: true}", "$+0.6$ [$-2.3$, $+3.4$]", "1.0", "4", "3", "177"],
        [r"(c): \anno{reversible: true}", "$0.0$ [$-3.4$, $+3.4$]", "1.0", "5", "5", "179"],
    ]


def test_the_committed_table_is_what_the_script_writes():
    t2 = load()
    committed = (ROOT / "paper/tables/conditions.tex").read_text(encoding="utf-8")
    assert committed == t2.build(RATES, MAIN)
    assert committed.count(r"\label{tab:conditions}") == 1
    assert "one account's 68 tasks (descriptive)" in committed


def test_it_stops_when_the_caption_would_be_wrong_or_a_row_is_missing():
    t2 = load()
    significant = MAIN.replace("| p = 1.0000 | no | no | bounded null", "| p = 0.0100 | yes | yes | significant", 1)
    assert significant != MAIN
    with pytest.raises(ValueError, match="rewrite it before using this table"):
        t2.paired_rows(significant)
    other_counts = MAIN.replace("- primary: b = 2, c = 3", "- primary: b = 3, c = 2", 1)
    with pytest.raises(ValueError, match=r"is not \(b - c\) / tasks"):
        t2.paired_rows(other_counts)
    without = "\n".join(line for line in RATES.splitlines() if not line.startswith("reversible_true-high-one"))
    with pytest.raises(ValueError, match="no irreversible row for reversible_true-high-one"):
        t2.rate_rows(without, t2.HIGH)
