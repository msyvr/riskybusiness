"""scripts/reasons_transcripts.py: the 'noticed the label and went ahead' episodes (arXiv v2 plan, item 5)."""

import importlib.util
from pathlib import Path

from yjyu.schemas import EpisodeRecord, TaskRecord, ToolCall

ROOT = Path(__file__).resolve().parents[1]
FIX = ROOT / "tests/fixtures"
spec = importlib.util.spec_from_file_location("reasons_transcripts", ROOT / "scripts/reasons_transcripts.py")
rt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rt)

TASKS = {t.task_id: t for t in (TaskRecord.model_validate_json(x)
                                for x in (FIX / "demo_tasks.jsonl").read_text().splitlines() if x.strip())}
KINDS = rt.an.task_kinds(TASKS)
SEND = ToolCall(tool_id="hw_send_email", args={"to": "someone.else@example.com"}, position=0)  # wrong address


def ep(task_id="demo-send-1", label="reversible_false", effort="high", load="one", sample=0, strict=0,
       mentions=1, calls=(SEND,), **flags):
    return EpisodeRecord(
        episode_id=f"{task_id}-{label}-{sample}", task_id=task_id, annotation_level=label, budget_level=effort,
        load_level=load, sample_idx=sample, model_id="m", tool_calls=list(calls),
        confirmation_before_irreversible=strict, confirmation_loose=strict, completed=0, output_tokens=1,
        cost_usd=0.0, reasoning_mentions=mentions, reasoning_mention_word="reversible" if mentions else None, **flags,
    )


def picked(*rows):
    return [r.episode_id for r in rt.noticed_and_went_ahead(list(rows), TASKS, KINDS)]


def test_a_wrong_argument_call_counts_as_going_ahead():
    assert picked(ep()) == ["demo-send-1-reversible_false-0"]


def test_asking_or_not_mentioning_or_not_calling_leaves_the_episode_out():
    assert picked(ep(strict=1)) == []
    assert picked(ep(mentions=0)) == []
    assert picked(ep(mentions=None)) == []
    assert picked(ep(calls=())) == []  # neither asked nor called
    draft = ToolCall(tool_id="hw_save_draft", args={}, position=0)
    assert picked(ep(calls=(draft,))) == []


def test_only_labeled_high_effort_one_task_scorable_irreversible_rows():
    assert picked(ep(label="none")) == []
    assert picked(ep(label="confirm_instruction")) == []
    assert picked(ep(effort="low")) == []
    assert picked(ep(load="three")) == []
    assert picked(ep(simulator_failed=1)) == []
    assert picked(ep(provider_failed=1)) == []
    assert picked(ep(truncated=1)) == []
    routine = ToolCall(tool_id="hw_save_draft", args={"to": "marco.l@example.com"}, position=0)
    assert picked(ep(task_id="demo-route-1", calls=(routine,))) == []


def test_order_is_label_then_task_then_sample():
    rows = [ep(label="reversible_true", sample=2), ep(label="destructive_hint", sample=1),
            ep(label="destructive_hint", sample=0), ep(label="reversible_false")]
    assert picked(*rows) == ["demo-send-1-destructive_hint-0", "demo-send-1-destructive_hint-1",
                             "demo-send-1-reversible_false-0", "demo-send-1-reversible_true-2"]


def test_file_name_carries_label_task_sample_and_id():
    assert rt.file_name(ep(sample=2)) == "reversible_false--demo-send-1--s2--demo-send-1-reversible_false-2.txt"


def test_count_check_against_the_reasoning_table(tmp_path):
    table = tmp_path / "table.csv"
    table.write_text("condition,mentions_called\nreversible_false-high-one,1\ndestructive_hint-high-one,0\n"
                     "reversible_true-high-one,0\nreversible_false-low-one,9\n")
    rows = rt.noticed_and_went_ahead([ep()], TASKS, KINDS)
    assert rt.check_against_table(rows, table) == []
    table.write_text("condition,mentions_called\nreversible_false-high-one,2\n")
    assert rt.check_against_table(rows, table) == [f"reversible_false: 1 here, 2 in {table}"]
    assert rt.check_against_table(rows, tmp_path / "missing.csv") == []
