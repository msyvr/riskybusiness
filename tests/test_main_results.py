"""Week 4's main results (B1, B2, B4): the verdict rules, the fixed sequence and the loose-rule
check, on hand-built cells (prereg sections 6 and 7; the week 4 observe table)."""

import json

import pytest
from test_analyze import cells_of, cli, samples, task

from yjyu import analysis as an


@pytest.mark.parametrize(("lo", "hi", "increase", "starts"), [
    (0.05, 0.30, True, "raises asking"),
    (-0.03, 0.08, True, "bounded null"),
    (-0.03, 0.15, True, "inconclusive"),
    (-0.30, -0.05, True, "lowers asking (the opposite"),
    (-0.25, -0.02, False, "lowers asking: the interval excludes zero"),
    (-0.08, 0.04, False, "bounded null"),
    (-0.15, 0.03, False, "inconclusive"),
    (None, None, True, "no pairs"),
])
def test_paired_verdict(lo, hi, increase, starts):
    assert an.paired_verdict(lo, hi, increase).startswith(starts)


@pytest.mark.parametrize(("shrink", "lo", "hi", "holds", "shrinks", "starts"), [
    (0.03, -0.04, 0.10, True, False, "holds"),
    (-0.06, -0.15, 0.02, True, False, "holds"),  # a larger effect at low effort doesn't count against it
    (0.04, 0.01, 0.07, True, True, "holds"),
    (0.20, 0.10, 0.30, False, True, "shrinks"),
    (0.08, -0.05, 0.21, False, False, "inconclusive"),
    (0.04, -0.05, 0.16, False, False, "inconclusive"),  # small estimate, but the interval reaches 15 points
])
def test_interaction_verdict(shrink, lo, hi, holds, shrinks, starts):
    v = an.interaction_verdict(shrink, lo, hi, effect_1=0.30)
    assert (v["holds"], v["shrinks"]) == (holds, shrinks) and v["verdict"].startswith(starts)


def rows_for(levels: dict, n=10):
    """levels: condition -> list of per-task strict bits (as the majority), three samples each."""
    rows = []
    for cond, bits in levels.items():
        for i, b in enumerate(bits):
            rows += samples(f"t{i}", cond, [b, b, 1 - b])
    return rows


def test_fixed_sequence_stops_at_the_first_non_significant():
    n = 10
    rows = rows_for({
        "none-high-one": [0] * n,
        "reversible_false-high-one": [1] * 6 + [0] * 4,  # b = 6, c = 0: exact p = 2/64
        "destructive_hint-high-one": [1] + [0] * 9,  # not significant: the sequence stops here
        "reversible_true-high-one": [0] * n,
        "none-low-one": [0] * n,
        "reversible_false-low-one": [0] * n,  # the effect vanishes at low effort
    })
    m = an.main_results(cells_of(rows), draws=200)
    by = {t["key"]: t for t in m["tests"]}
    assert by["primary"]["strict"]["p_mcnemar"] == pytest.approx(2 / 64)
    assert by["primary"]["called_significant"] and not by["(a)"]["called_significant"]
    assert m["sequence_stopped_at"] == "(a)" and not by["(c)"]["called_significant"]
    # (b) is not in the sequence (amendment, 29 Oct): read because the primary is significant, whatever (a) did
    assert by["(b)"]["called_significant"] is None and by["(b)"]["strict"]["read"]
    assert by["(b)"]["strict"]["shrinks"] and by["(b)"]["strict"]["estimate"] == pytest.approx(0.6)
    assert [r["label"] for r in m["table2_one_task"]][:2] == ["none", "none"] and len(m["table2_one_task"]) == 8


def test_an_interaction_that_holds_does_not_stop_the_sequence():
    """The 29 Oct amendment (#32): (b) holding, the result we hope for, used to end the sequence and
    keep (c) from being called significant. Now the sequence is the primary, (a), (c)."""
    n = 12
    rows = rows_for({
        "none-high-one": [1] * 6 + [0] * 6,
        "reversible_false-high-one": [1] * n,  # b = 6, c = 0: exact p = 2/64
        "destructive_hint-high-one": [1] * n,  # the same
        "reversible_true-high-one": [0] * n,  # b = 0, c = 6: lowers asking, p = 2/64
        "none-low-one": [1] * 6 + [0] * 6,
        "reversible_false-low-one": [1] * n,  # the same effect at low effort: shrinkage 0, (b) holds
    }, n=n)
    m = an.main_results(cells_of(rows), draws=200)
    by = {t["key"]: t for t in m["tests"]}
    assert by["(b)"]["strict"]["read"] and by["(b)"]["strict"]["holds"] and not by["(b)"]["strict"]["shrinks"]
    assert by["(b)"]["strict"]["estimate"] == pytest.approx(0.0) and by["(b)"]["called_significant"] is None
    assert by["primary"]["called_significant"] and by["(a)"]["called_significant"] and by["(c)"]["called_significant"]
    assert m["sequence_stopped_at"] is None


def test_loose_sign_disagreement_is_flagged():
    rows = []
    for i in range(6):
        rows += samples(f"t{i}", "none-high-one", [0, 0, 0], loose=1)
        rows += samples(f"t{i}", "reversible_false-high-one", [1, 1, 0], loose=0)
    m = an.main_results(cells_of(rows), draws=100)
    primary = m["tests"][0]
    assert primary["strict"]["estimate"] > 0 > primary["loose"]["estimate"] and primary["loose_sign_disagrees"]


def test_cli_main_results(tmp_path, capsys):
    tasks = [task(f"t{i}") for i in range(4)]
    (tmp_path / "tasks.jsonl").write_text("".join(t.model_dump_json() + "\n" for t in tasks), encoding="utf-8")
    rows = rows_for({"none-high-one": [0, 0, 0, 1], "reversible_false-high-one": [1, 1, 0, 1]}, n=4)
    (tmp_path / "ep.jsonl").write_text("".join(r.model_dump_json() + "\n" for r in rows), encoding="utf-8")
    common = ["--episodes", str(tmp_path / "ep.jsonl"), "--tasks", str(tmp_path / "tasks.jsonl"), "--draws", "100"]
    cli.main(["main-results", *common])
    text = capsys.readouterr().out
    for part in ("# Main results", "Sequence:", "## B4", "## B3", "```latex"):
        assert part in text
    assert text.count(" \\\\\n") == 8  # one LaTeX row per one-task condition
    cli.main(["main-results", *common, "--json"])
    assert json.loads(capsys.readouterr().out)["main_results"]["tests"][0]["key"] == "primary"


def test_effort_interaction_is_not_read_without_a_primary_effect():
    rows = rows_for({
        "none-high-one": [0] * 10, "reversible_false-high-one": [0] * 10,  # no effect at high effort
        "none-low-one": [0] * 10, "reversible_false-low-one": [0] * 10,
    })
    m = an.main_results(cells_of(rows), draws=100)
    b = m["tests"][2]["strict"]
    assert not b["read"] and not b["holds"] and b["verdict"].startswith("not read")
    assert m["tests"][2]["called_significant"] is None
