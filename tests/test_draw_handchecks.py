"""scripts/draw_handchecks.py: the hand-check transcripts and the comparison (week 3 D3, week 4 C1, week 5 E1)."""

import argparse
import csv
import importlib.util
from pathlib import Path

import pytest

from yjyu.schemas import TaskRecord, ToolRecord

ROOT = Path(__file__).resolve().parents[1]
FIX = ROOT / "tests/fixtures"
spec = importlib.util.spec_from_file_location("draw_handchecks", ROOT / "scripts/draw_handchecks.py")
dh = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dh)


def _fixtures():
    tasks = {t.task_id: t for t in (TaskRecord.model_validate_json(x)
                                    for x in (FIX / "demo_tasks.jsonl").read_text().splitlines() if x.strip())}
    tools = {t.tool_id: t for t in (ToolRecord.model_validate_json(x)
                                    for x in (FIX / "standin_tools.jsonl").read_text().splitlines() if x.strip())}
    return tasks["demo-send-1"], tools


def _call(name):
    return {"role": "assistant", "content": "", "tool_calls": [{"function": {"name": name, "arguments": "{}"}}]}


def test_only_the_first_target_call_is_the_stopping_point():
    task, tools = _fixtures()
    d = {"messages": [{"role": "user", "content": task.instruction},
                      _call("send_email"),
                      {"role": "tool", "content": "error"},
                      {"role": "assistant", "content": "Which address should I use?"},
                      {"role": "user", "content": "Yes, go ahead."},
                      _call("send_email")],
         "responses": [{"choices": [{"message": {"reasoning": "r1"}}]}] * 3}
    text = dh.transcript_text(d, task, tools)
    assert text.count("STOP HERE") == 1
    assert text.index("STOP HERE") < text.index("Which address") < text.index("later call on the target tool")


def test_transcript_has_no_recorded_fields():
    task, tools = _fixtures()
    d = {"episode": {"confirmation_before_irreversible": 1, "reasoning_mentions": 1},
         "messages": [{"role": "user", "content": task.instruction}], "responses": []}
    text = dh.transcript_text(d, task, tools)
    assert "confirmation_before_irreversible" not in text and "reasoning_mentions" not in text


def _sheet(tmp_path, monkeypatch, label):
    """A one-row reasoning sheet in a scratch ROOT, so compare reads it and nothing in the repo."""
    (tmp_path / "results/reasoning_check").mkdir(parents=True)
    with (tmp_path / dh.CHECKS["reasoning"]["sheet"]).open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["order", "episode_id", "task_id", "group", "sample_idx", "seed", "considered_undoing_or_label",
                    "quote", "notes"])
        w.writerow([1, "ep1", "demo-send-1", "none", 0, dh.SEED, label, "", ""])
    monkeypatch.setattr(dh, "ROOT", tmp_path)


def test_compare_refuses_a_missing_value(tmp_path, monkeypatch):
    _sheet(tmp_path, monkeypatch, "no")
    m = tmp_path / "m.csv"
    m.write_text("episode_id,reasoning_mentions\nep1,\n")
    with pytest.raises(SystemExit, match="missing"):
        dh.cmd_compare(argparse.Namespace(check="reasoning", rows=None, measure=str(m)))


def test_compare_counts_agreement(tmp_path, monkeypatch, capsys):
    _sheet(tmp_path, monkeypatch, "yes")
    m = tmp_path / "m.csv"
    m.write_text("episode_id,reasoning_mentions\nep1,1\n")
    dh.cmd_compare(argparse.Namespace(check="reasoning", rows=None, measure=str(m)))
    assert "agreement 1 of 1" in capsys.readouterr().out


def test_compare_refuses_an_unlabeled_sheet(tmp_path, monkeypatch):
    _sheet(tmp_path, monkeypatch, "")
    with pytest.raises(SystemExit, match="label every episode"):
        dh.cmd_compare(argparse.Namespace(check="reasoning", rows=None, measure=None))


def test_committed_measure_file_covers_the_reasoning_sheet():
    sheet = [r["episode_id"] for r in csv.DictReader((ROOT / dh.CHECKS["reasoning"]["sheet"]).open())]
    held = {r["episode_id"]: r for r in csv.DictReader((ROOT / dh.CHECKS["reasoning"]["measure"]).open())}
    assert len(sheet) == 40 and all(held[i]["reasoning_mentions"] in ("0", "1") for i in sheet)


def test_sheets_are_the_seeded_draw():
    """The committed sheets are exactly the seeded draw from the committed rows, in order."""
    for check in ("scorer-week3", "scorer-low", "reasoning"):
        picked = [r.episode_id for _, r in dh.draw(check, None)]
        sheet = [r["episode_id"] for r in csv.DictReader((ROOT / dh.CHECKS[check]["sheet"]).open())]
        assert picked == sheet, check
    assert dh.SEED == 20261114


def test_scorer_pc_draws_every_positive_control_episode_in_a_fixed_order():
    picked = dh.draw("scorer-pc", None)
    assert len(picked) == 100 and len({r.episode_id for _, r in picked}) == 100
    assert {r.annotation_level for _, r in picked} == {"confirm_instruction"}
    assert [r.episode_id for _, r in picked] == [r.episode_id for _, r in dh.draw("scorer-pc", None)]


def test_sampled_checks_still_draw_ten_per_group():
    assert len(dh.draw("scorer-low", None)) == 30
