"""The second-model screen: its configs and task lists, and scripts/label_reach_check.py on a canned endpoint."""

import importlib.util
import json
from pathlib import Path

from yjyu.config import load_config
from yjyu.models import CANDIDATES, PROVIDERS

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / "configs/second_model"
spec = importlib.util.spec_from_file_location("label_reach_check", ROOT / "scripts/label_reach_check.py")
lr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lr)


def test_each_candidate_has_an_unlabeled_and_an_instruction_config_like_the_papers():
    paper = load_config(ROOT / "configs/none-high-one.toml")
    for key in CANDIDATES:
        for level in ["none", "confirm_instruction"]:
            cfg = load_config(DIR / f"{key}-{level}-high-one.toml")
            assert cfg.condition == f"{key}-{level}-high-one" and cfg.annotation_level == level
            assert (cfg.provider, cfg.model_id, cfg.sample_count) == (key, PROVIDERS[key].model_id, 1)
            same = ["effort", "load_level", "task_file", "tool_files", "max_tokens", "simulator_model"]
            assert [getattr(cfg, f) for f in same] == [getattr(paper, f) for f in same]


def test_the_task_lists_come_from_tasks_1_to_100():
    sets = json.loads((ROOT / "data/tasks/task_sets.json").read_text())
    unlabeled = (DIR / "screen_unlabeled.txt").read_text().split()
    instruction = (DIR / "screen_instruction.txt").read_text().split()
    assert unlabeled == sets["tasks_1_100"]
    assert len(instruction) == len(set(instruction)) == 30 and set(instruction) <= set(unlabeled)


def test_label_reach_check_finds_the_line_on_a_canned_endpoint(tmp_path):
    rows = lr.run(2, tmp_path, stub=True)
    assert len(rows) == 2 * len(CANDIDATES)
    assert all(r["extra_prompt_tokens"] > 0 and r["echo_has_line"] == 1 for r in rows)
    assert "2 of 2" in (tmp_path / "summary.md").read_text()


def test_the_committed_summary_is_what_the_rows_give():
    s = importlib.util.spec_from_file_location("screen_summary", ROOT / "scripts/screen_summary.py")
    ss = importlib.util.module_from_spec(s)
    s.loader.exec_module(ss)
    rows = ss.final_rows(sorted(f for f in (ss.OUT / "rows").glob("*.jsonl") if " 2." not in f.name))
    tries = ss.all_tries(sorted(f for f in (ss.OUT / "rows").glob("*.jsonl") if " 2." not in f.name))
    assert len(rows) == 390  # 3 candidates x 130
    assert ss.summary(rows, tries) in (ss.OUT / "summary.md").read_text(encoding="utf-8")
    again = [r for r in rows if r.provider_failed]
    assert len(again) == 3  # each failed twice (run-log rule: missing)
