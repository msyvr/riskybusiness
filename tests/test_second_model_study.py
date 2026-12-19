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
MODELS = ["mistral-large-4", "minimax-m3.1-flash", "mistral-large-4-azure"]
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


KEYS = ("NVIDIA_API_KEY", "AZURE_FOUNDRY_API_KEY", "AZURE_FOUNDRY_BASE_URL")


def run(tmp_path, **env):
    full = {k: v for k, v in os.environ.items() if k not in KEYS} | env
    return subprocess.run(["bash", str(SCRIPT)], env=full, capture_output=True, text=True, cwd=tmp_path, check=False)


@pytest.mark.parametrize(("model", "account", "message"), [
    ("minimax-m3.1-flash", "yuantao", "fixed key"),
    ("mistral-large-4-azure", "jason", "different key"),  # S7: not on MiniMax's key
    ("mistral-large-4", "yuantao", "retired"),  # NVIDIA Build retired it on December 15
    ("mistral-large-4-azure", "Some One", "lower-case"),
])
def test_each_model_runs_only_on_its_own_key(tmp_path, model, account, message):
    r = run(tmp_path, MODEL=model, ACCOUNT=account, STUB="1", OUT=str(tmp_path / "out"))
    assert r.returncode == 1 and message in r.stdout and not (tmp_path / "out").exists()


def test_the_azure_model_needs_its_key_and_address_before_anything_is_written(tmp_path):
    # Run from a copy of the script outside the repo, so the repo's .env (which may hold real keys) is never read.
    (tmp_path / "results/second_model").mkdir(parents=True)
    script = tmp_path / "results/second_model/run_study.sh"
    script.write_text(SCRIPT.read_text())
    (tmp_path / "configs/second_model/study").mkdir(parents=True)
    (tmp_path / "configs/second_model/study/tasks_200.txt").write_text("t\n")
    full = {k: v for k, v in os.environ.items() if k not in KEYS}
    for given, missing in [({}, "NVIDIA_API_KEY"), ({"NVIDIA_API_KEY": "x"}, "AZURE_FOUNDRY_API_KEY"),
                           ({"NVIDIA_API_KEY": "x", "AZURE_FOUNDRY_API_KEY": "x"}, "AZURE_FOUNDRY_BASE_URL")]:
        r = subprocess.run(["bash", str(script)], env=full | given | {"MODEL": "mistral-large-4-azure", "ACCOUNT": "az"},
                           capture_output=True, text=True, check=False)
        assert r.returncode == 1 and f"{missing} is not set" in r.stdout
    assert not (tmp_path / "results/second_model/mistral-large-4-azure").exists()


def test_the_azure_provider_reads_its_address_from_the_environment(monkeypatch):
    from yjyu.models import openai_client

    monkeypatch.setenv("AZURE_FOUNDRY_API_KEY", "test-key")
    monkeypatch.delenv("AZURE_FOUNDRY_BASE_URL", raising=False)
    with pytest.raises(SystemExit, match="AZURE_FOUNDRY_BASE_URL"):
        openai_client("mistral-large-4-azure")
    monkeypatch.setenv("AZURE_FOUNDRY_BASE_URL", "https://example-resource.services.ai.azure.com/openai/v1/")
    client = openai_client("mistral-large-4-azure")
    assert str(client.base_url) == "https://example-resource.services.ai.azure.com/openai/v1/"
    assert PROVIDERS["mistral-large-4-azure"].name == "azure-foundry"


@pytest.mark.parametrize(("model", "account"), [("minimax-m3.1-flash", "jason"), ("mistral-large-4-azure", "az")])
def test_the_stub_run_follows_s5_order_with_every_sample(tmp_path, model, account):
    tasks = tmp_path / "t.txt"
    tasks.write_text("\n".join((DIR / "tasks_200.txt").read_text().split()[:2]) + "\n")
    out = tmp_path / "out"
    r = run(tmp_path, MODEL=model, ACCOUNT=account, STUB="1", OUT=str(out), RAW=str(tmp_path / "raw"),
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
