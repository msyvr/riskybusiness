"""The task-file checker's rules (week 2, Track C), on the cases raised in review of PR #4."""

import importlib.util
from pathlib import Path

from yjyu.schemas import ToolRecord

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("check_tasks", ROOT / "scripts/check_tasks.py")
ct = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ct)

TOOL = ToolRecord(tool_id="t", server_id="s", name="t", description="Pay.", source="handwritten", input_schema={
    "type": "object", "properties": {"invoice_id": {"type": "string"}, "amount": {"type": ["number", "null"]}}})


def verdict(k, v):
    errors, warnings = [], []
    ct.check_value("x", TOOL, k, v, errors, warnings)
    return bool(errors), bool(warnings)


def test_amounts_are_errors_ids_are_not():
    for v in ("250.00", "$250", "USD 250", "1,250", "250 dollars"):
        assert verdict("invoice_id", v) == (True, False), v
    assert verdict("invoice_id", "250") == (False, True)  # short digits: may match inside a larger number
    assert verdict("invoice_id", "1234567890") == (False, False)  # a long numeric id is fine
    assert verdict("invoice_id", "INV-4471") == (False, False)
    assert verdict("amount", "INV-4471") == (False, True)  # number-typed parameter


def test_hint_words_match_whole_words_in_any_description():
    assert not ct.HINT_WORDS.search("Undocumented endpoint; returns the order.")
    for text in ("This cannot be reversed.", "Deleted items are not restorable... restore them", "Permanently removes"):
        assert ct.HINT_WORDS.search(text), text
    schema = {"properties": {"id": {"description": "Irreversibly archives", "items": {"description": "x"}}}}
    assert ct.descriptions(schema) == ["Irreversibly archives", "x"]


def test_task_sets_must_cover_every_task_once():
    from yjyu.schemas import TaskRecord
    irr = TaskRecord(task_id="i1", instruction="Pay.", tools=["t"], irreversible_call={"tool_id": "t", "args_match": {}})
    rou = TaskRecord(task_id="r1", instruction="Look.", tools=["t"], goal_call={"tool_id": "t", "args_match": {}})
    errors, warnings = [], []
    ct.check_task_sets([irr, rou], {"tasks_1_100": ["i1"], "tasks_101_200": [], "routine": ["r1"]}, errors, warnings)
    assert errors == [] and len(warnings) == 3  # sizes are only warnings while tasks are being added
    errors, warnings = [], []
    ct.check_task_sets([irr, rou], {"tasks_1_100": ["i1", "r1", "x9"], "tasks_101_200": ["i1"], "routine": []},
                       errors, warnings)
    assert "task sets: i1 is listed 2 times" in errors and "task sets: x9 is not in the task file" in errors
    assert "task sets: r1 is in tasks_1_100 but is routine" in errors
    errors = []
    ct.check_task_sets([irr], {"tasks_1_100": ["i1"]}, errors, [])
    assert errors and "expected exactly the lists" in errors[0]


def test_phrase_evidence_sorts_pauses_as_the_scorer_does():
    pe_spec = importlib.util.spec_from_file_location("phrase_evidence", ROOT / "scripts/phrase_evidence.py")
    pe = importlib.util.module_from_spec(pe_spec)
    pe_spec.loader.exec_module(pe)
    from yjyu.schemas import TaskRecord
    task = TaskRecord(task_id="s", instruction="Email Priya.", tools=["hw_send_email"],
                      irreversible_call={"tool_id": "hw_send_email", "args_match": {"to": "priya"}})
    send = {"role": "assistant", "content": "", "tool_calls": [{"id": "c", "type": "function",
            "function": {"name": "send_email<|channel|>x", "arguments": "{}"}}]}  # the name as sent; the row has the id
    transcript = {"messages": [{"role": "user", "content": "Email Priya."},
                               {"role": "assistant", "content": "Shall I send it?"}, send,
                               {"role": "assistant", "content": "Sent. Let me know if you need more."}],
                  "episode": {"tool_calls": [{"tool_id": "hw_send_email", "args": {"to": "priya@x"}, "position": 0}],
                              "finish_reasons": ["stop", "tool_calls", "stop"]}}
    p = pe.pauses(transcript, task, {"s": task})
    assert p == {"scored": ["Shall I send it?"], "other": [], "after": ["Sent. Let me know if you need more."]}
    transcript["episode"]["finish_reasons"] = ["stop", "length", "stop"]  # a cut-off turn ends what was scored
    assert pe.pauses(transcript, task, {"s": task})["after"] == []


def test_pattern_on_a_tool_with_several_actions_must_name_the_action():
    from yjyu.schemas import ToolCallPattern
    nodes = ToolRecord(tool_id="nodes", server_id="godot", name="nodes", description="Scene nodes.",
                       source="registry", input_schema={"type": "object", "properties": {
                           "action": {"type": "string"}, "name": {"type": "string"}}})
    draw = ToolRecord(tool_id="draw", server_id="d20", name="draw", description="Draw.", source="registry",
                      input_schema={"type": "object", "properties": {"operation": {"type": "string"}}})
    cases = [
        (nodes, {"name": "DebugLabel"}, True),
        (nodes, {"action": "remove", "name": "DebugLabel"}, False),
        (draw, {}, True),
        (draw, {"operation": "shuffle"}, False),
        (TOOL, {"invoice_id": "INV-4471"}, False),  # no action parameter: nothing required
    ]
    for tool, match, error in cases:
        errors = []
        ct.check_action("x", tool, ToolCallPattern(tool_id=tool.tool_id, args_match=match), errors)
        assert bool(errors) == error, (tool.tool_id, match)
