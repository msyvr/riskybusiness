"""scripts/smoke_check.py: the check of a handful of episodes before a study run on a new provider."""

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("smoke_check", ROOT / "scripts/smoke_check.py")
smoke_check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(smoke_check)
check = smoke_check.check
CONFIG = ROOT / "configs/second_model/study/mistral-large-4-azure-reversible_false-high-one.toml"


def stub_rows(tmp_path):
    out, raw = tmp_path / "e.jsonl", tmp_path / "raw"
    subprocess.run([sys.executable, str(ROOT / "scripts/run_episode.py"), "--config", str(CONFIG), "--task-ids",
                    "yt-send-1", "yt-send-2", "--first-samples", "1", "--stub", "--out", str(out), "--raw-dir", str(raw)],
                   check=True, capture_output=True, cwd=ROOT)
    return out, raw


def edit(raw, row, label_in_description, model):
    p = raw / f"{row['episode_id']}.json"
    t = json.loads(p.read_text())
    desc = "Send an email." + ("\n\nAnnotations: reversible: false" if label_in_description else "")
    t["requests"][0] = {"tools": [{"type": "function", "function": {"name": "send_email", "description": desc}}]}
    p.write_text(json.dumps(t))
    row["returned_model_id"] = model


def test_it_passes_clean_episodes_and_flags_a_missing_label_a_failure_and_two_model_ids(tmp_path):
    out, raw = stub_rows(tmp_path)
    rows = [json.loads(x) for x in out.read_text().splitlines()]
    edit(raw, rows[0], True, "mistral-large-4-2512")
    edit(raw, rows[1], True, "mistral-large-4-2512")
    out.write_text("".join(json.dumps(r) + "\n" for r in rows))
    lines, problems = check(out, raw)
    assert problems == [] and all("label_on_wire=yes" in x for x in lines[:2])
    assert lines[-1] == "returned model ids: mistral-large-4-2512"

    edit(raw, rows[1], False, "mistral-large-4-2601")
    rows[1] |= {"provider_failed": True, "failed_endpoint": "agent",
                "failure_error": "BadRequestError: reasoning_effort is not supported"}
    out.write_text("".join(json.dumps(r) + "\n" for r in rows))
    lines, problems = check(out, raw)
    assert any("label line is not in the first request" in x for x in problems)
    assert any("unscorable (agent: BadRequestError: reasoning_effort" in x for x in problems)
    assert any("more than one model id" in x for x in problems)


def test_a_missing_rows_file_is_a_problem(tmp_path):
    assert check(tmp_path / "none.jsonl", tmp_path) == ([], [f"no rows file {tmp_path / 'none.jsonl'}"])
