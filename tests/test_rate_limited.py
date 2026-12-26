"""A rate limit (HTTP 429) doesn't use up an episode's re-run (second-model prereg, S6, entry of December 18):
schemas.rate_limited, run_episode.py --set-aside-rate-limited, and run_study.sh stopping after a pass that leaves one."""

import importlib.util
import os
import subprocess
from pathlib import Path

from yjyu.schemas import EpisodeRecord, rate_limited

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "tests/fixtures/demo_config.toml"
SCRIPT = ROOT / "results/second_model/run_study.sh"
spec = importlib.util.spec_from_file_location("run_episode", ROOT / "scripts/run_episode.py")
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)
ERROR_429 = "RateLimitError: Error code: 429 - {'status': 429, 'title': 'Too Many Requests'}"  # MiniMax's, #86


def rows(path):
    return [EpisodeRecord.model_validate_json(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def as_429(row, endpoint="agent"):
    return row.model_copy(update={"provider_failed": 1, "failed_endpoint": endpoint, "failure_error": ERROR_429})


def test_rate_limited_is_a_provider_failure_with_429_in_its_error(tmp_path):
    out = tmp_path / "e.jsonl"
    runner.main(["--config", str(DEMO), "--stub", "--out", str(out), "--raw-dir", str(tmp_path / "raw"),
                 "--task-ids", "demo-send-1", "--first-samples", "1"])
    (ok,) = rows(out)
    assert not rate_limited(ok)
    assert rate_limited(as_429(ok)) and rate_limited(as_429(ok, "simulator"))
    other = ok.model_copy(update={"provider_failed": 1, "failed_endpoint": "agent",
                                  "failure_error": "InternalServerError: Error code: 503"})
    assert not rate_limited(other)
    assert not rate_limited(as_429(ok).model_copy(update={"provider_failed": 0}))


def seeded(tmp_path, name):
    """A file whose first episode failed on a 429 and whose second failed on something else, both on their first try."""
    out = tmp_path / name
    args = ["--config", str(DEMO), "--stub", "--out", str(out), "--raw-dir", str(tmp_path / "raw"), "--first-samples", "1"]
    runner.main([*args, "--task-ids", "demo-send-1"])
    runner.main([*args, "--task-ids", "demo-route-1"])
    a, b = rows(out)
    b = b.model_copy(update={"provider_failed": 1, "failed_endpoint": "agent", "failure_error": "APIConnectionError: x"})
    out.write_text(as_429(a).model_dump_json() + "\n" + b.model_dump_json() + "\n", encoding="utf-8")
    return out, args


def test_the_flag_moves_429_rows_unchanged_and_runs_those_episodes_as_new(tmp_path, capsys):
    out, args = seeded(tmp_path, "cell-part0.jsonl")
    before = out.read_text(encoding="utf-8").splitlines()
    capsys.readouterr()
    runner.main([*args, "--task-ids", "demo-send-1", "demo-route-1", "--set-aside-rate-limited"])
    printed = capsys.readouterr().out
    moved = tmp_path / "rate_limited" / "cell-part0.jsonl"
    assert moved.read_text(encoding="utf-8").splitlines() == [before[0]]  # unchanged, same file name
    assert "re-run demo-send-1" not in printed  # as if for the first time
    assert "re-run demo-route-1 sample 0: its first try failed" in printed  # other failures count as before
    after = out.read_text(encoding="utf-8").splitlines()
    assert after[0] == before[1] and len(after) == 3
    assert [(r.task_id, r.provider_failed) for r in rows(out)[1:]] == [("demo-send-1", 0), ("demo-route-1", 0)]
    runner.main([*args, "--task-ids", "demo-send-1", "--set-aside-rate-limited"])  # nothing left to move
    assert len(moved.read_text(encoding="utf-8").splitlines()) == 1 and len(rows(out)) == 3


def test_without_the_flag_a_429_row_still_uses_up_the_re_run(tmp_path, capsys):
    _, args = seeded(tmp_path, "e.jsonl")
    capsys.readouterr()
    runner.main([*args, "--task-ids", "demo-send-1"])
    assert "re-run demo-send-1 sample 0: its first try failed" in capsys.readouterr().out
    assert not (tmp_path / "rate_limited").exists()


def test_a_row_already_set_aside_is_not_written_twice(tmp_path):
    out, _ = seeded(tmp_path, "e.jsonl")
    first = out.read_text(encoding="utf-8").splitlines()[0]
    (tmp_path / "rate_limited").mkdir()
    (tmp_path / "rate_limited" / "e.jsonl").write_text(first + "\n", encoding="utf-8")  # a crash after the append
    assert runner.set_aside_rate_limited(out) == 1
    assert (tmp_path / "rate_limited" / "e.jsonl").read_text(encoding="utf-8").splitlines() == [first]
    assert len(out.read_text(encoding="utf-8").splitlines()) == 1


def run_study(tmp_path, out, tasks):
    env = {k: v for k, v in os.environ.items() if k not in ("NVIDIA_API_KEY",)}
    env |= {"MODEL": "minimax-m3.1-flash", "ACCOUNT": "jason", "STUB": "1", "STEP": "2", "OUT": str(out),
            "RAW": str(tmp_path / "raw"), "TASKS": str(tasks)}
    return subprocess.run(["bash", str(SCRIPT)], env=env, capture_output=True, text=True, cwd=tmp_path, check=False)


def test_the_run_script_moves_429_rows_first_and_stops_after_a_pass_that_leaves_one(tmp_path):
    first_task = (ROOT / "configs/second_model/study/tasks_200.txt").read_text().split()[0]
    tasks = tmp_path / "t.txt"
    tasks.write_text(first_task + "\n")
    out = tmp_path / "out"
    r = run_study(tmp_path, out, tasks)  # step 2: the positive control, one sample, one task
    assert r.returncode == 0, r.stdout + r.stderr
    unit = out / "minimax-m3.1-flash-confirm_instruction-high-one-part0.jsonl"
    (row,) = rows(unit)
    unit.write_text(as_429(row).model_dump_json() + "\n", encoding="utf-8")
    r = run_study(tmp_path, out, tasks)  # the 429 row moves before anything runs; the episode runs as new
    assert r.returncode == 0, r.stdout + r.stderr
    assert len(rows(out / "rate_limited" / unit.name)) == 1 and [x.provider_failed for x in rows(unit)] == [0]
    (out / "elsewhere.jsonl").write_text(as_429(row).model_dump_json() + "\n", encoding="utf-8")  # left after a pass
    r = run_study(tmp_path, out, tasks)
    assert r.returncode == 2 and "STOPPED: 1 episode(s) failed on a rate limit" in r.stdout
    log = (out / "logs/passes.log").read_text().splitlines()
    assert log[-2].startswith("step 2 sample0 pass 1 finished") and log[-1].startswith("STOPPED")  # no pass 2
