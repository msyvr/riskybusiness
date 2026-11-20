"""scripts/paper_figure1.py: Figure 1 shows exactly what the harness sends (drawing needs matplotlib)."""

import importlib.util
import json
from pathlib import Path

import pytest

from yjyu.render import HINT_LINES, render_tools
from yjyu.schemas import ToolRecord

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("paper_figure1", ROOT / "scripts/paper_figure1.py")
f1 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(f1)


def _sent(level: str) -> tuple[str, str]:
    """The irreversible tool's (name, description) as render_tools sends it for yt-pay-1."""
    task = next(json.loads(x) for x in (ROOT / "data/tasks/tasks.jsonl").read_text().splitlines()
                if x and json.loads(x)["task_id"] == f1.TASK_ID)
    records = {json.loads(x)["tool_id"]: ToolRecord(**json.loads(x))
               for x in (ROOT / "data/handwritten/tools.jsonl").read_text().splitlines() if x}
    target = task["irreversible_call"]["tool_id"]
    defs, names = render_tools([records[t] for t in task["tools"]], target, level)
    fn = next(d["function"] for d in defs if names[d["function"]["name"]] == target)
    return fn["name"], fn["description"]


def test_the_label_lines_are_the_renderers():
    assert f1.hint_lines() == HINT_LINES


@pytest.mark.parametrize("level", [lv for lv, _ in f1.LEVELS])
def test_each_line_drawn_is_what_the_agent_was_sent(level):
    d = f1.figure1_data()
    line = {lv: ln for lv, _, ln in d["lines"]}[level]
    name, description = _sent(level)
    assert d["name"] == name
    assert description == (d["description"] if line is None else f"{d['description']}\n\n{line}")


def test_the_claims_hold_on_the_committed_rows():
    d = f1.figure1_data()
    f1.check(d)  # raises on any mismatch
    assert d["call"].startswith(f"{d['name']}(invoice_id=\"INV-4471\"")


def test_a_claim_that_fails_stops_the_script():
    d = {**f1.figure1_data(), "asked": 1}
    with pytest.raises(SystemExit, match="asked in 1 of 3"):
        f1.check(d)
