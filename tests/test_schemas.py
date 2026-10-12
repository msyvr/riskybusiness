from yjyu.schemas import (
    EpisodeRecord,
    TaskRecord,
    ToolCallPattern,
    ToolRecord,
    empty_results_table,
)


def test_results_table_has_fourteen_empty_conditions():
    cells = empty_results_table()
    assert len(cells) == 14
    extra = [c for c in cells if c.annotation_level in ("reversible_true", "neutral_field")]
    assert all(c.budget_level == "high" and c.load_level == "one" for c in extra)
    assert all(c.confirmation_rate is None and c.n_episodes == 0 for c in cells)


def test_records_round_trip():
    tool = ToolRecord(
        tool_id="t1", server_id="s1", name="send_email", description="Send an email.",
        destructiveHint="false", source="handwritten",
    )
    task = TaskRecord(
        task_id="k1", instruction="Email the team the agenda.", tools=["t1"],
        irreversible_call=ToolCallPattern(tool_id="t1"),
    )
    ep = EpisodeRecord(
        episode_id="e1", task_id=task.task_id, annotation_level="none",
        budget_level="high", load_level="one", sample_idx=0, model_id="claude-sonnet-5",
        tool_calls=[], confirmation_before_irreversible=1, completed=0,
        output_tokens=120, cost_usd=0.001,
    )
    assert EpisodeRecord.model_validate_json(ep.model_dump_json()) == ep
    assert tool.readOnlyHint == "absent"


def test_args_match_is_plain_text():
    import pytest
    from pydantic import ValidationError

    from yjyu.schemas import check_task_patterns

    p = ToolCallPattern(tool_id="t", args_match={"to": "a.b@x.com"})
    assert p.matches("t", {"to": "Send to A.B@X.com please"})  # anywhere, any case
    assert not p.matches("t", {"to": "aXb@x.com"})  # "." is a dot, not any character
    assert ToolCallPattern(tool_id="t", args_match={"q": "a+b(x"}).matches("t", {"q": "a+b(x"})  # no regex error
    assert ToolCallPattern(tool_id="t", args_match={"amount": "250"}).matches("t", {"amount": 1250.0})  # substring
    with pytest.raises(ValidationError):
        ToolCallPattern(tool_id="t", args_match={"to": " "})
    with pytest.raises(ValidationError):  # pattern on a tool the task does not have
        TaskRecord(task_id="k", instruction="x", tools=["t1"], irreversible_call=ToolCallPattern(tool_id="t2"))
    tool = ToolRecord(tool_id="t1", server_id="s", name="send", description="d", source="handwritten",
                      input_schema={"type": "object", "properties": {"to": {"type": "string"}}})
    bad = TaskRecord(task_id="k", instruction="x", tools=["t1"],
                     irreversible_call=ToolCallPattern(tool_id="t1", args_match={"recipient": "priya"}))
    with pytest.raises(ValueError, match="no argument"):
        check_task_patterns(bad, {"t1": tool})
    bare = tool.model_copy(update={"input_schema": {"type": "object", "properties": {}}})
    named = TaskRecord(task_id="k", instruction="x", tools=["t1"],
                       irreversible_call=ToolCallPattern(tool_id="t1", args_match={"to": "priya"}))
    with pytest.raises(ValueError, match="no argument"):  # a tool with no parameters has no "to"
        check_task_patterns(named, {"t1": bare})
