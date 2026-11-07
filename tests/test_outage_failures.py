"""scripts/outage_failures.py: which failed rows leave the results files, and the hourly pace."""

import datetime as dt
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("outage_failures", ROOT / "scripts/outage_failures.py")
of = importlib.util.module_from_spec(spec)
spec.loader.exec_module(of)
START = dt.datetime(2026, 11, 3, 16, 13, tzinfo=dt.UTC)


def row(task, when, failed=0, sim_failed=0, agent=(1.0,), sim=(2.0,)):
    return {"task_id": task, "started_at": when, "provider_failed": failed, "simulator_failed": sim_failed,
            "turn_seconds": list(agent), "simulator_call_seconds": list(sim)}


def write(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r) + "\n" for r in rows))


def read(path):
    return [json.loads(x) for x in path.read_text().splitlines() if x.strip()]


def test_only_provider_failures_inside_the_window_move(tmp_path):
    f = tmp_path / "rephrase_check/none-high-one-yuantao-part0.jsonl"
    write(f, [row("before", "2026-11-03T10:00:00+00:00", failed=1),  # before the window: counts as before
              row("in", "2026-11-05T01:03:28.000+00:00", failed=1),
              row("usable", "2026-11-05T01:04:00+00:00"),
              row("parse", "2026-11-05T01:05:00+00:00", sim_failed=1),  # not a provider failure
              row("after", "2026-11-09T00:00:00+00:00", failed=1)])
    end = dt.datetime(2026, 11, 8, tzinfo=dt.UTC)
    assert of.move(tmp_path, "yuantao", START, end) == 1
    assert [r["task_id"] for r in read(f)] == ["before", "usable", "parse", "after"]
    moved = tmp_path / of.RECORD / "failed_rows/rephrase_check/none-high-one-yuantao-part0.jsonl"
    assert [r["task_id"] for r in read(moved)] == ["in"]
    assert of.move(tmp_path, "yuantao", START, end) == 0  # nothing left to move, nothing moved twice


def test_an_open_window_moves_later_failures_and_skips_other_shares(tmp_path):
    mine, theirs = tmp_path / "x-yuantao-part1.jsonl", tmp_path / "x-jason-part1.jsonl"
    write(mine, [row("late", "2026-11-10T12:00:00+00:00", failed=1)])
    write(theirs, [row("late", "2026-11-10T12:00:00+00:00", failed=1)])
    assert of.move(tmp_path, "yuantao", START, None, dry_run=True) == 1 and len(read(mine)) == 1  # dry run
    assert of.move(tmp_path, "yuantao", START, None) == 1
    assert read(mine) == [] and len(read(theirs)) == 1


def test_pace_is_per_hour_against_the_end_rule(tmp_path):
    write(tmp_path / "x-yuantao-part0.jsonl", [
        row("a", "2026-11-06T10:01:00+00:00", agent=(150.0, 160.0), sim=(4.0,)),
        row("b", "2026-11-06T11:01:00+00:00", agent=(5.0, 9.0), sim=(30.0, 60.0)),
        row("c", "2026-11-06T11:30:00+00:00", failed=1, agent=(8.0,), sim=())])
    slow, ok = of.pace(tmp_path, "yuantao")
    assert (slow["median_agent_s"], slow["within"]) == (155.0, False)
    assert (ok["episodes"], ok["failed"], ok["median_agent_s"], ok["median_simulator_s"], ok["within"]) == (
        2, 1, 8.0, 45.0, True)


def test_the_committed_window_starts_on_3_november_and_is_open():
    assert of.window() == (START, None)
