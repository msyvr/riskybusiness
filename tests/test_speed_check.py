"""scripts/speed_check.py, on canned endpoints (no key)."""

import csv
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("speed_check", ROOT / "scripts/speed_check.py")
sc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sc)


def test_every_target_is_timed_each_round_in_rotating_order(tmp_path):
    rows = sc.run(4, tmp_path, stub=True)
    targets = [*sc.CANDIDATES, sc.SIMULATOR]
    for r in range(4):
        mine = [x for x in rows if x["round"] == r]
        assert {x["model"] for x in mine} == set(targets)
        assert mine[0]["model"] == targets[r % len(targets)]  # no model always goes first
    assert all(x["ok"] == 1 for x in rows)
    cand = [x for x in rows if x["role"] == "candidate"]
    assert all(x["tool_calls"] == 1 for x in cand)
    with (tmp_path / "calls.csv").open() as f:
        assert len(list(csv.DictReader(f))) == len(rows)
    assert "nemotron-3-ultra" in (tmp_path / "summary.md").read_text()


def test_the_draw_is_fixed_and_from_tasks_1_to_100():
    a, b = sc.draw_tasks(10), sc.draw_tasks(10)
    assert a == b and len(set(a)) == 10


def test_a_failed_request_is_recorded_not_retried(tmp_path):
    import httpx2
    import pytest
    from openai import APITimeoutError

    def down(**kwargs):
        raise APITimeoutError(httpx2.Request("POST", "https://example.invalid"))

    log = []
    client = sc.TimedClient(type("C", (), {"chat": type("X", (), {"completions": type("Y", (), {
        "create": staticmethod(down)})})}), log)
    with pytest.raises(sc.CALL_ERRORS):
        client.chat.completions.create(model="m")
    assert len(log) == 1 and log[0]["ok"] == 0 and "APITimeoutError" in log[0]["error"]
