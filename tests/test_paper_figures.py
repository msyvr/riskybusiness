"""scripts/paper_figures.py: the numbers behind Figures 2 and 3 (drawing needs matplotlib and isn't tested)."""

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("paper_figures", ROOT / "scripts/paper_figures.py")
pf = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pf)
TEXT = pf.FROZEN.read_text(encoding="utf-8")


def test_figure2_reads_every_bar_from_the_frozen_file():
    bars = pf.figure2_data(TEXT)
    assert [b["level"] for b in bars] == [*pf.LEVELS, "confirm_instruction"]
    for b in bars:
        assert b["lo"] <= b["rate"] <= b["hi"] and b["episodes"] > 0
        lo, hi = pf.wilson(b["asked"], b["episodes"])  # the rounded count gives back the file's interval
        assert (round(lo, 3), round(hi, 3)) == (b["lo"], b["hi"])
    assert pf.routine_rate(TEXT)["episodes"] > 0


def test_figure3_counts_match_the_frozen_mention_rates():
    fig3 = pf.figure3_data(pf._final_rows(pf.ROW_GLOBS), pf.irreversible_tasks())
    pf.check_against_frozen(fig3, TEXT)  # raises on any mismatch
    episodes = {b["level"]: b["episodes"] for b in pf.figure2_data(TEXT)}
    for b in fig3:
        assert b["episodes"] == episodes[b["level"]]  # the same scorable episodes as Figure 2
        assert b["asked"] + b["proceeded"] + b["stopped"] == b["mentioned"] and b["stopped"] >= 0


def test_a_count_that_disagrees_with_the_frozen_file_stops_the_script():
    bad = [{"level": "reversible_false", "episodes": 551, "mentioned": 10, "asked": 0, "proceeded": 10,
            "stopped": 0}]
    with pytest.raises(SystemExit, match="frozen file says"):
        pf.check_against_frozen(bad, TEXT)


def test_a_rerun_replaces_its_failed_try(tmp_path, monkeypatch):
    row = {"task_id": "t", "annotation_level": "none", "budget_level": "high", "load_level": "one", "sample_idx": 0,
           "truncated": 0, "provider_failed": 0}
    # the scorable re-run first, then a failed row for the same episode: the re-run stays
    (tmp_path / "a.jsonl").write_text(json.dumps({**row, "simulator_failed": 0, "x": "rerun"}) + "\n"
                                      + json.dumps({**row, "simulator_failed": 1, "x": "failed"}) + "\n")
    monkeypatch.setattr(pf, "ROOT", tmp_path)
    rows = pf._final_rows(["*.jsonl"])
    assert len(rows) == 1 and rows[0]["x"] == "rerun"
