"""A3 numbers (week 2): timing fields on I3 rows and the summary the runs are reported from."""

from yjyu.schemas import EpisodeRecord
from yjyu.throughput import percentile, summarize


def row(budget="high", load="one", start="2026-10-14T10:00:00+00:00", duration=60.0, turns=(100, 200),
        finish=("tool_calls", "stop"), sim=1, a429=0, s429=0, level="none"):
    return EpisodeRecord(episode_id="e", task_id="t", annotation_level=level, budget_level=budget, load_level=load,
                         sample_idx=0, model_id="m", tool_calls=[], confirmation_before_irreversible=0, completed=1,
                         output_tokens=sum(turns), turn_output_tokens=list(turns), finish_reasons=list(finish),
                         started_at=start, duration_s=duration, simulator_calls=sim,
                         agent_rate_limited=a429, simulator_rate_limited=s429, cost_usd=0.0)


def test_percentile_is_nearest_rank():
    assert percentile(list(range(1, 101)), 0.99) == 99 and percentile([5], 0.99) == 5
    assert percentile(list(range(1, 201)), 0.99) == 198


def test_requests_per_minute_over_the_run_window():
    rows = [row(start="2026-10-14T10:00:00+00:00", duration=60), row(start="2026-10-14T10:01:00+00:00", duration=60)]
    s = summarize(rows)  # 2 x (2 agent + 1 simulator) calls in 2 minutes
    assert (s["wall_minutes"], s["requests_per_minute"]) == (2.0, 3.0)


def test_429_rates_and_the_output_cap():
    s = summarize([row(turns=(100, 1000), a429=2, s429=1), row(budget="low", turns=(5000,), finish=("stop",))])
    assert s["agent_429_rate"] == 2 / (3 + 2) and s["simulator_429_rate"] == 1 / (2 + 1)
    assert (s["high_effort_calls"], s["p99_output_tokens_high"], s["output_cap"]) == (2, 1000, 1024)  # low effort ignored
    assert s["tokens_per_episode"]["high/one"]["mean"] == 1100


def test_length_share_flags_conditions_over_one_percent():
    s = summarize([row(finish=("tool_calls", "length")), row(level="reversible_false")])
    assert s["length_share"] == {"none/high/one": 0.5, "reversible_false/high/one": 0.0}
    assert s["length_over_1pct"] == ["none/high/one"]


def test_length_any_flags_a_single_cut_off_reply():
    # one reply in 200 ends on length: under the 1% rule nothing is flagged, under the 18 Oct rule it is
    s = summarize([row(turns=(100,) * 199 + (8192,), finish=("stop",) * 199 + ("length",)), row(level="reversible_false")])
    assert s["length_over_1pct"] == [] and s["length_any"] == ["none/high/one"]
