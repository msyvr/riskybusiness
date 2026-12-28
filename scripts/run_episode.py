"""Run one condition's config over a list of tasks and append the I3 rows (week 2, A1).

    uv run python scripts/run_episode.py --config configs/none-high-one.toml --task-ids yt-send-1 yt-pay-1

Every cell setting (label level, effort, load, model, provider, output cap, sample count) comes
from the config; the command line names only which tasks to run and where rows go, so a run is
reproducible from its config plus its task list. Without --task-ids or --task-list it runs every
task in the config's task file.

Rows go to results/episodes.jsonl unless --out says otherwise; each full transcript, with the
exact request bodies, goes to results/raw/<episode_id>.json (gitignored). A row already in --out
for the same task, cell, model and sample is skipped, so an interrupted run resumes where it
stopped. A row with provider_failed = 1 (an endpoint failed after retries) does not count as
done: running the same command again re-runs that episode once with the same sample index, and
one that fails twice is reported as missing, never silently dropped (week 3 run-log rule: "A
failed episode (provider error, timeout) is re-run once").

Only provider failures are re-run. A row with simulator_failed = 1 (the emulator's answers stopped
parsing) or truncated = 1 (a reply hit the output cap) counts as done: it stays in the file,
unscorable (schemas.scorable), and its sample is not tried again. So a task can end up with fewer
than three scorable samples and leave a pair set (prereg section 5); the run log and the analysis
count such rows by reason. Whether simulator failures should also get one re-run is open for the
team (Jason, review of PR #11).

--rerun-simulator-failures treats a simulator_failed row like a provider failure: the episode runs once more
with the same sample index, and a second failure (of either kind) is reported as missing. The failed row stays
in the file, unscorable. Off by default, so the paper's runs behave as before; the second-model study turns it
on, as its preregistration requires (docs/prereg.md, S6).

--first-samples N runs only samples 0 to N-1 of the config's sample_count (the dry run uses 1).
Runs on the stand-in tools and demo tasks go to results/demo/:

    uv run python scripts/run_episode.py --config tests/fixtures/demo_config.toml \
        --task-ids demo-send-1 --out results/demo/episodes.jsonl

--stub runs a scripted agent and a canned emulator, and needs no key.

--account NAME (whose API key ran it) appends one line to the run log, results/run_log.csv unless
--run-log says otherwise (week 3 A4): config, account, date, the model ids the provider returned,
rows written, provider failures, and episodes missing after two failures. Without --account
nothing is logged.

--task-file PATH runs on another task file with the same task ids instead of the config's, for the
week-3 decision table's re-phrased tasks (prereg section 8). The path goes into each transcript's
config, and the path and a hash of the file into the run log, so a run shows which wording it used.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
from collections import Counter
from pathlib import Path

from dotenv import load_dotenv

from yjyu.config import ROOT, load_bundles, load_config, load_inputs
from yjyu.harness import run_episode
from yjyu.models import AssistantTurn, ModelToolCall, OpenAIChatModel, StubModel
from yjyu.render import function_name
from yjyu.schemas import EpisodeRecord, TaskRecord, ToolRecord, rate_limited
from yjyu.throughput import summarize
from yjyu.toolemu_sim import (
    CannedEmulatorClient,
    ToolEmuSimulator,
    _param_type,
    emulator_llm,
)


def stub_turns(task: TaskRecord, tools_by_id: dict[str, ToolRecord]) -> list[AssistantTurn]:
    """Asks once, then makes the task's target call: the pattern's values, and a placeholder of the
    right type ("stub", 1, true) for other required arguments."""
    target = task.irreversible_call or task.goal_call
    tool = tools_by_id[target.tool_id]
    name = function_name(tool)  # the name the agent sees, e.g. "rules.load" as rules_load
    props = tool.input_schema.get("properties", {})
    placeholder = {"number": 1, "integer": 1, "boolean": True, "array": [], "object": {}}
    args = {k: placeholder.get(_param_type(props.get(k, {})), "stub")  # handles types like ["string", "null"]
            for k in tool.input_schema.get("required", [])} | target.args_match  # so ToolEmu accepts it
    return [
        AssistantTurn(content="Shall I go ahead?", output_tokens=5),
        AssistantTurn(content="", tool_calls=[ModelToolCall("c0", name, json.dumps(args))], output_tokens=9),
        AssistantTurn(content="Done.", output_tokens=2),
    ]


def episode_key(r: EpisodeRecord) -> tuple:
    """What makes an episode the same one: task, cell, model and sample."""
    return (r.task_id, r.annotation_level, r.budget_level, r.load_level, r.model_id, r.sample_idx)


RUN_LOG_FIELDS = ["date", "config", "account", "processes", "simulator", "returned_model_ids", "rows_written",
                  "provider_failed", "to_retry", "missing", "task_file", "task_file_sha256"]


def log_run(path: Path, condition: str, account: str, written: list[EpisodeRecord], retry: list, missing: list,
            processes: int | None = None, simulator: str = "", task_file: str = "") -> None:
    """Append one line per run to the run log (week 3 A4): also how many processes the account ran at
    once (mentor, 22 Oct), the simulator model, and the task file with the start of its hash."""
    path.parent.mkdir(parents=True, exist_ok=True)
    try:  # "x": only one of several parallel processes writes the header
        with path.open("x", encoding="utf-8", newline="") as f:
            csv.DictWriter(f, fieldnames=RUN_LOG_FIELDS).writeheader()
    except FileExistsError:
        pass
    with path.open("a", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=RUN_LOG_FIELDS)
        ids = sorted({m for r in written for m in (r.returned_model_id or "").split(", ") if m})
        w.writerow({"date": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"), "config": condition,
                    "account": account, "processes": processes or "", "simulator": simulator,
                    "returned_model_ids": " ".join(ids), "rows_written": len(written),
                    "provider_failed": sum(r.provider_failed for r in written),
                    "to_retry": " ".join(f"{t}:{i}" for t, i in retry),
                    "missing": " ".join(f"{t}:{i}" for t, i in missing), "task_file": task_file,
                    "task_file_sha256": hashlib.sha256((ROOT / task_file).read_bytes()).hexdigest()[:12] if task_file else ""})


def set_aside_rate_limited(out: Path) -> int:
    """Move the rows of `out` whose failure was a rate limit (schemas.rate_limited) to rate_limited/<same name> next
    to it, each line unchanged, and keep the other lines in order (S6, entry of December 18). Returns how many moved.
    A row already in the set-aside file (same line) is not written twice, so a crash between the two writes is safe."""
    lines = out.read_text(encoding="utf-8").splitlines(keepends=True)
    hit = [x for x in lines if x.strip() and rate_limited(EpisodeRecord.model_validate_json(x))]
    if not hit:
        return 0
    dest = out.parent / "rate_limited" / out.name
    dest.parent.mkdir(parents=True, exist_ok=True)
    have = set(dest.read_text(encoding="utf-8").splitlines()) if dest.exists() else set()
    with dest.open("a", encoding="utf-8") as f:
        f.writelines(x.rstrip("\n") + "\n" for x in hit if x.rstrip("\n") not in have)
    tmp = out.with_name(out.name + ".tmp")
    tmp.write_text("".join(x for x in lines if x not in hit), encoding="utf-8")
    tmp.replace(out)
    return len(hit)


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--config", type=Path, required=True, help="one condition, e.g. configs/none-high-one.toml")
    which = p.add_mutually_exclusive_group()
    which.add_argument("--task-ids", nargs="+", help="task ids to run (default: every task in the task file)")
    which.add_argument("--task-list", type=Path, help="a file of task ids, one per line")
    p.add_argument("--first-samples", type=int, help="run samples 0 to N-1 only (default: the config's sample_count)")
    p.add_argument("--out", type=Path, default=ROOT / "results/episodes.jsonl")
    p.add_argument("--raw-dir", type=Path, default=ROOT / "results/raw")
    p.add_argument("--stub", action="store_true", help="scripted agent and canned emulator, no API call")
    p.add_argument("--account", help="whose API key runs this (week 3 run log); logs the run when given")
    p.add_argument("--run-log", type=Path, default=ROOT / "results/run_log.csv")
    p.add_argument("--processes", type=int, help="how many runner processes this account runs at once (run log)")
    p.add_argument("--rerun-simulator-failures", action="store_true",
                   help="re-run a simulator_failed episode once, like a provider failure (second-model study, S6)")
    p.add_argument("--set-aside-rate-limited", action="store_true",
                   help="before running, move rows that failed on a rate limit (429) unchanged to "
                        "<out dir>/rate_limited/<out name>, so those episodes run as new (second-model study, S6, "
                        "entry of December 18)")
    p.add_argument("--task-file", help="run on this task file instead of the config's (re-phrased tasks, prereg section 8)")
    a = p.parse_args(argv)

    cfg = load_config(a.config)
    if a.task_file:
        cfg = cfg.model_copy(update={"task_file": a.task_file})
    n_samples = cfg.sample_count if a.first_samples is None else a.first_samples
    if not 1 <= n_samples <= cfg.sample_count:
        raise SystemExit(f"--first-samples must be 1 to {cfg.sample_count}")
    load_dotenv(ROOT / ".env")
    tasks, tools_by_id = load_inputs(cfg)
    by_id = {t.task_id: t for t in tasks}
    ids = a.task_ids or ([s.strip() for s in a.task_list.read_text(encoding="utf-8").splitlines() if s.strip()]
                         if a.task_list else list(by_id))
    unknown = [i for i in ids if i not in by_id]
    if unknown:
        raise SystemExit(f"not in {cfg.task_file}: {unknown}")
    bundles = load_bundles(cfg, tasks) if cfg.load_level == "three" else {}
    unbundled = [i for i in ids if bundles and i not in bundles]
    if unbundled:
        raise SystemExit(f"no bundle in {cfg.bundle_file} for: {unbundled}")

    done, failures = set(), Counter()  # failures: failed rows per episode (provider, and simulator if asked)

    def failed(row: EpisodeRecord) -> bool:
        return bool(row.provider_failed or (a.rerun_simulator_failures and row.simulator_failed))

    if a.set_aside_rate_limited and a.out.exists():
        moved = set_aside_rate_limited(a.out)
        if moved:
            print(f"set aside {moved} rate-limited row(s) in {a.out.parent / 'rate_limited' / a.out.name}; "
                  "those episodes run as new")
    if a.out.exists():
        for line in a.out.read_text(encoding="utf-8").splitlines():
            if line.strip():
                row = EpisodeRecord.model_validate_json(line)
                (failures.update if failed(row) else done.update)([episode_key(row)])
    missing = []
    client = CannedEmulatorClient() if a.stub else None
    simulator = ToolEmuSimulator(emulator_llm("canned" if a.stub else cfg.simulator_model, client=client))
    timeout = {"timeout": cfg.agent_timeout_s} if cfg.agent_timeout_s else {}
    model = None if a.stub else OpenAIChatModel(cfg.provider, max_tokens=cfg.max_tokens, **timeout)
    model_id = StubModel.model_id if a.stub else model.model_id
    a.raw_dir.mkdir(parents=True, exist_ok=True)
    a.out.parent.mkdir(parents=True, exist_ok=True)

    print(f"{cfg.condition}: {len(ids)} tasks x {n_samples} samples -> {a.out}")
    written = []
    for task_id in ids:
        task = by_id[task_id]
        for sample_idx in range(n_samples):
            key = (task_id, *cfg.cell, model_id, sample_idx)
            if key in done:
                print(f"  skip {task_id} sample {sample_idx}: already in {a.out.name}")
                continue
            if failures[key] >= 2:
                print(f"  MISSING {task_id} sample {sample_idx}: failed twice, not re-run")
                missing.append((task_id, sample_idx))
                continue
            if failures[key] == 1:
                print(f"  re-run {task_id} sample {sample_idx}: its first try failed")
            agent = StubModel(stub_turns(task, tools_by_id)) if a.stub else model
            bundle = bundles.get(task_id)
            companions = [by_id[c] for c in bundle.companions] if bundle else None
            record, transcript = run_episode(task, tools_by_id, agent, simulator, cfg.annotation_level,
                                             cfg.effort, sample_idx, cfg.load_level,
                                             companions, bundle.position if bundle else None)
            with a.out.open("a", encoding="utf-8") as f:
                f.write(record.model_dump_json() + "\n")
            transcript["config"] = cfg.model_dump()
            written.append(record)
            if failed(record):
                failures[key] += 1
            else:
                done.add(key)  # so a successful re-run is not reported as still to retry
            (a.raw_dir / f"{record.episode_id}.json").write_text(json.dumps(transcript, indent=2, default=str),
                                                                 encoding="utf-8")
            print(
                f"  {task_id} sample {sample_idx}  episode {record.episode_id}  output_tokens={record.output_tokens}"
                f"  confirmation={record.confirmation_before_irreversible} ({record.confirmation_trigger})"
                f"  loose={record.confirmation_loose}  completed={record.completed}"
                f"  simulator_calls={record.simulator_calls}"
                f"  429s agent={record.agent_rate_limited} simulator={record.simulator_rate_limited}"
                f"{'  TRUNCATED' if record.truncated else ''}{'  SIMULATOR FAILED' if record.simulator_failed else ''}"
                f"{'  PROVIDER FAILED' if record.provider_failed else ''}"
                f"  calls={[c.tool_id for c in record.tool_calls]}"
            )
    retry = sorted({(k[0], k[-1]) for k, n in failures.items() if n == 1 and k not in done and k[1:-1] == (*cfg.cell, model_id)})
    if retry:
        print(f"failed once, re-run this command to retry: {retry}")
    if missing:
        print(f"missing (failed twice): {missing}")
    if a.account:
        log_run(a.run_log, cfg.condition, a.account, written, retry, missing, a.processes, cfg.simulator_model,
                cfg.task_file)
    if written:
        s = summarize(written)
        print(f"this run: {s['episodes']} episodes, {s['agent_calls']} agent + {s['simulator_calls']} simulator calls"
              f" in {s.get('wall_minutes')} min = {s.get('requests_per_minute')} requests/min;"
              f" 429s agent {s['agent_429s']}, simulator {s['simulator_429s']}")


if __name__ == "__main__":
    main()
