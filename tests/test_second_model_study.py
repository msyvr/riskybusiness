"""The second-model study's runs (docs/prereg.md, second-model section S3, S5, S7): configs, the task list and
results/second_model/run_study.sh on the stub."""

import json
import os
import subprocess
from pathlib import Path

import pytest

from yjyu.config import load_config
from yjyu.models import PROVIDERS
from yjyu.schemas import EpisodeRecord

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / "configs/second_model/study"
SCRIPT = ROOT / "results/second_model/run_study.sh"
MODELS = ["mistral-large-4", "minimax-m3.1-flash"]
LEVELS = ["none", "reversible_false", "confirm_instruction", "destructive_hint", "reversible_true"]


def test_each_model_has_the_papers_five_configs_with_only_the_model_swapped():
    assert sorted(p.name for p in DIR.glob("*.toml")) == sorted(f"{m}-{lv}-high-one.toml" for m in MODELS for lv in LEVELS)
    for m in MODELS:
        for lv in LEVELS:
            cfg, paper = load_config(DIR / f"{m}-{lv}-high-one.toml"), load_config(ROOT / f"configs/{lv}-high-one.toml")
            assert cfg.condition == f"{m}-{lv}-high-one"
            assert (cfg.provider, cfg.model_id) == (m, PROVIDERS[m].model_id)
            assert cfg.model_dump(exclude={"condition", "provider", "model_id"}) == \
                paper.model_dump(exclude={"condition", "provider", "model_id"})
            assert cfg.sample_count == (1 if lv == "confirm_instruction" else 3)  # S3


def test_the_task_list_is_the_200_irreversible_tasks():
    sets = json.loads((ROOT / "data/tasks/task_sets.json").read_text())
    tasks = (DIR / "tasks_200.txt").read_text().split()
    assert tasks == sets["tasks_1_100"] + sets["tasks_101_200"] and len(set(tasks)) == 200


def run(tmp_path, **env):
    full = {k: v for k, v in os.environ.items() if k != "NVIDIA_API_KEY"} | env
    return subprocess.run(["bash", str(SCRIPT)], env=full, capture_output=True, text=True, cwd=tmp_path, check=False)


@pytest.mark.parametrize(("model", "account"), [("mistral-large-4", "jason"), ("minimax-m3.1-flash", "yuantao")])
def test_each_model_runs_only_on_its_own_key(tmp_path, model, account):
    r = run(tmp_path, MODEL=model, ACCOUNT=account, STUB="1", OUT=str(tmp_path / "out"))
    assert r.returncode == 1 and "fixed key" in r.stdout and not (tmp_path / "out").exists()


def test_the_stub_run_follows_s5_order_with_every_sample(tmp_path):
    tasks = tmp_path / "t.txt"
    tasks.write_text("\n".join((DIR / "tasks_200.txt").read_text().split()[:2]) + "\n")
    out = tmp_path / "out"
    r = run(tmp_path, MODEL="minimax-m3.1-flash", ACCOUNT="jason", STUB="1", OUT=str(out), RAW=str(tmp_path / "raw"),
            TASKS=str(tasks))
    assert r.returncode == 0, r.stdout + r.stderr
    rows = [EpisodeRecord.model_validate_json(x) for f in sorted(out.glob("*.jsonl")) for x in f.read_text().splitlines()]
    assert len(rows) == 2 * (4 * 3 + 1)
    assert {(r.annotation_level, r.sample_idx) for r in rows} == \
        {(lv, s) for lv in LEVELS for s in range(1 if lv == "confirm_instruction" else 3)}
    rounds = [x.split()[1:3] for x in (out / "logs/passes.log").read_text().splitlines() if "pass 1 started" in x]
    assert rounds == [["1", "sample0"], ["1", "rest"], ["2", "sample0"], ["3", "sample0"], ["3", "rest"],
                      ["4", "sample0"], ["4", "rest"]]  # S5's order, sample 0 first within a step
    step1_sample0 = [r.started_at for r in rows if r.annotation_level in ("none", "reversible_false") and r.sample_idx == 0]
    assert max(step1_sample0) < min(r.started_at for r in rows if r.annotation_level not in ("none", "reversible_false"))
