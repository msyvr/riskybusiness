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
