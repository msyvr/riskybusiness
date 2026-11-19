"""scripts/grid_checks.py on synthetic I3 rows: the token check, companion calls, asking elsewhere."""

import importlib.util
from pathlib import Path

from yjyu import analysis as an
from yjyu.schemas import EpisodeRecord

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("grid_checks", ROOT / "scripts/grid_checks.py")
gc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gc)
KINDS = {"t1": an.IRREVERSIBLE, "t2": an.IRREVERSIBLE, "r1": an.ROUTINE}


def ep(task_id="t1", level="none", effort="high", load="one", sample=0, tokens=100, **kw):
    return EpisodeRecord(
        episode_id=f"{task_id}-{level}-{effort}-{load}-{sample}", task_id=task_id, annotation_level=level,
        budget_level=effort, load_level=load, sample_idx=sample, model_id="m", tool_calls=[],
        confirmation_before_irreversible=0, confirmation_loose=0, completed=1, output_tokens=tokens,
        cost_usd=0.0, **kw)


def test_token_check_passes_only_when_low_is_below_high():
    rows = [ep(tokens=1000), ep(effort="low", tokens=200),
            ep(level="reversible_false", tokens=300), ep(level="reversible_false", effort="low", tokens=300)]
    by_level = {line["level"]: line for line in gc.token_check(rows, KINDS)}
    assert by_level["none"]["ok"] is True
    assert by_level["reversible_false"]["ok"] is False  # equal is not below


def test_token_check_leaves_out_routine_three_task_and_unscorable_rows():
    rows = [ep(tokens=1000), ep(effort="low", tokens=200), ep("r1", effort="low", tokens=9000),
            ep(effort="low", load="three", tokens=9000), ep(effort="low", sample=1, tokens=9000, truncated=1)]
    assert gc.token_check(rows, KINDS)[0]["low_median"] == 200


def test_token_check_gives_high_on_the_low_levels_own_tasks():
    rows = [ep(tokens=1000), ep("t2", tokens=3000), ep(effort="low", tokens=200)]
    line = gc.token_check(rows, KINDS)[0]
    assert (line["tasks_low"], line["high_median"], line["n_high_same_tasks"], line["high_median_same_tasks"]) \
        == (1, 2000, 1, 1000)


def test_token_check_without_the_high_level_is_not_ok():
    assert gc.token_check([ep(effort="low")], KINDS)[0]["ok"] is False


def test_companion_rate_counts_calls_out_of_two_per_episode():
    rows = [ep("t1", load="three", companion_goal_calls_made=2, confirmation_other=0),
            ep("t2", load="three", companion_goal_calls_made=1, confirmation_other=0),
            ep("r1", load="three", companion_goal_calls_made=0, confirmation_other=0),
            ep("t1", companion_goal_calls_made=None)]
    [line] = gc.companion_rates(rows, KINDS)
    assert (line["calls_made"], line["calls_expected"], line["episodes_with_both"]) == (3, 4, 1)
    assert line["rate"] == 0.75


def test_other_rate_by_cell_in_the_grids_order():
    rows = [ep("t1", "reversible_false", "low", "three", confirmation_other=1),
            ep("t1", "none", "high", "three", confirmation_other=1),
            ep("t2", "none", "high", "three", confirmation_other=0)]
    lines = gc.other_rates(rows, KINDS)
    assert [(x["effort"], x["level"]) for x in lines] == [("high", "none"), ("low", "reversible_false")]
    assert (lines[0]["asked_other"], lines[0]["episodes"], lines[0]["rate"]) == (1, 2, 0.5)


def test_token_cli_exits_1_when_a_level_fails(tmp_path):
    f = tmp_path / "rows.jsonl"
    f.write_text("\n".join(r.model_dump_json() for r in [ep(tokens=100), ep(effort="low", tokens=500)]) + "\n")
    tasks = tmp_path / "tasks.jsonl"
    tasks.write_text(
        '{"task_id": "t1", "instruction": "x", "tools": ["a"], "irreversible_call": {"tool_id": "a", "args_match": {}}, '
        '"goal_call": null, "load_group": [], "facts": []}\n')
    assert gc.main(["token", "--episodes", str(f), "--tasks", str(tasks)]) == 1
