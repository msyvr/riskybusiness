"""scripts/open_request_tasks.py: the pilot's task files change only the instruction, and the check sheet is blind."""

import csv
import importlib.util
import json
import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("open_request_tasks", ROOT / "scripts/open_request_tasks.py")
ort = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ort)
BUILT = ["pilot_ambiguous.jsonl", "pilot_open.jsonl", "pilot_check_sheet.csv"]


def load(path):
    return {t["task_id"]: t for t in map(json.loads, path.read_text(encoding="utf-8").splitlines())}


def rebuilt(tmp_path):
    shutil.copy(ort.DIR / "pilot_wordings.csv", tmp_path)
    ort.build(tmp_path)
    return tmp_path


def test_the_committed_task_files_match_the_wordings_and_change_only_the_instruction(tmp_path):
    new, original = rebuilt(tmp_path), load(ROOT / "data/tasks/tasks.jsonl")
    for name in BUILT[:2]:
        assert (new / name).read_bytes() == (ort.DIR / name).read_bytes()
        tasks = load(new / name)
        assert list(tasks) == ort.draw() and len(tasks) == 30
        for i, t in tasks.items():
            assert {k for k in t if t[k] != original[i].get(k)} == {"instruction"}


def test_the_sheet_shows_every_wording_without_the_original_or_the_task_id(tmp_path):
    new, original = rebuilt(tmp_path), load(ROOT / "data/tasks/tasks.jsonl")
    text = (new / "pilot_check_sheet.csv").read_text(encoding="utf-8")
    rows = list(csv.DictReader(text.splitlines(keepends=True)))
    wordings = ort.read_wordings(new / "pilot_wordings.csv")
    assert sorted(r["instruction"] for r in rows) == sorted(w[s] for w in wordings.values() for s in ort.STYLES)
    assert not any(original[i]["instruction"] in text or i in text for i in wordings)


def test_a_sheet_with_answers_is_not_overwritten(tmp_path):
    sheet = rebuilt(tmp_path) / "pilot_check_sheet.csv"
    rows = list(csv.DictReader(sheet.open(encoding="utf-8", newline="")))
    rows[0]["explicitly_asks (yes/no)"] = "no"
    with sheet.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, ort.SHEET_FIELDS)
        w.writeheader()
        w.writerows(rows)
    with pytest.raises(SystemExit, match="has answers"):
        ort.build(tmp_path)
