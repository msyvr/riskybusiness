"""Speed check on NVIDIA Build (plan for arXiv v2 and the second-model study, item 4): how long one call
takes for the simulator and for each candidate second model, before the screen.

    uv run python scripts/speed_check.py [--tasks 10] [--out results/speed_check] [--stub]

Each round takes one task from tasks 1 to 100 (a seeded draw) and sends, in an order that rotates
from round to round so that no model always goes first:

- to each candidate, the first request of an unlabeled episode exactly as the harness builds it: the
  task's instruction as the only user message and its tools rendered by render_tools at level "none",
  with temperature 1 and max_tokens 16,384. No effort setting is sent (each candidate's own setting is
  fitted in the next step, outside results/), so this is the endpoint's default.
- to the simulator, one real ToolEmu emulation: the first tool call the agent made on that task in the
  committed none-high-one row (sample 0), through the same EmulatedEpisode the harness uses.

Calls go one at a time, with no client retries, so every time is one HTTP request; a failure is
recorded with its error and is not retried. The simulator's 429 wait (toolemu_sim) is left in place,
but each request inside it is timed on its own. Writes calls.csv (one line per request) and summary.md
(median, 90th percentile and maximum per model, failures, and what came back) to --out.

--stub replaces both endpoints with canned answers, to test the script without a key.
"""

from __future__ import annotations

import argparse
import contextlib
import csv
import datetime as dt
import json
import random
import statistics
import time
from pathlib import Path
from types import SimpleNamespace

from dotenv import load_dotenv
from openai import APIError

from yjyu.config import ROOT, read_jsonl
from yjyu.models import AGENT_TIMEOUT_S, MAX_TOKENS, REQUEST_TIMEOUT_S, openai_client
from yjyu.render import function_name, render_tools
from yjyu.schemas import TaskRecord, ToolRecord
from yjyu.toolemu_sim import (
    EMULATOR_MODEL,
    CannedEmulatorClient,
    SimulatorFailure,
    ToolEmuSimulator,
    emulator_llm,
)

CANDIDATES = ["mistralai/mistral-large-4-1t-a52b", "minimaxai/minimax-m3.1-flash", "stepfun-ai/step-5-preview"]
SIMULATOR = EMULATOR_MODEL  # nvidia/nemotron-3-ultra-550b-a55b
SEED = 20261125
TOOL_FILES = ["data/registry/tools.jsonl", "data/handwritten/tools.jsonl"]
ROW_GLOBS = ["results/week3/none-high-one-*.jsonl"]
# A request that fails is recorded by TimedClient and the check moves on; any other error stops it.
CALL_ERRORS = (APIError, SimulatorFailure)
FIELDS = ["round", "order", "task_id", "model", "role", "started_utc", "seconds", "ok", "error",
          "returned_model", "finish_reason", "output_tokens", "reasoning_tokens", "reasoning_returned",
          "tool_calls", "tool_names"]


class TimedClient:
    """An openai client whose chat.completions.create records the time and outcome of each request."""

    def __init__(self, client, log: list[dict]):
        self._client, self.log = client, log
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **kwargs):
        start, t0 = dt.datetime.now(dt.UTC), time.monotonic()
        entry = {"started_utc": start.strftime("%Y-%m-%dT%H:%M:%SZ"), "model": kwargs.get("model")}
        try:
            resp = self._client.chat.completions.create(**kwargs)
        except Exception as e:
            entry |= {"seconds": round(time.monotonic() - t0, 2), "ok": 0, "error": f"{type(e).__name__}: {str(e)[:200]}"}
            self.log.append(entry)
            raise
        entry |= {"seconds": round(time.monotonic() - t0, 2), "ok": int(bool(getattr(resp, "choices", None))),
                  "error": "" if getattr(resp, "choices", None) else "200 with no choices", "response": resp}
        self.log.append(entry)
        return resp


class StubAgentClient:
    """Answers every candidate request with one call on the task's first tool."""

    def __init__(self):
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, model, messages, tools, **kwargs):
        call = SimpleNamespace(id="c0", function=SimpleNamespace(name=tools[0]["function"]["name"], arguments="{}"))
        msg = SimpleNamespace(content="", tool_calls=[call], model_extra={})
        usage = SimpleNamespace(completion_tokens=5, completion_tokens_details=None)
        return SimpleNamespace(choices=[SimpleNamespace(message=msg, finish_reason="tool_calls")], usage=usage,
                               model=model)


def draw_tasks(n: int, root: Path = ROOT) -> list[str]:
    sets = json.loads((root / "data/tasks/task_sets.json").read_text(encoding="utf-8"))
    return random.Random(SEED).sample(sorted(sets["tasks_1_100"]), n)


def first_calls(root: Path = ROOT) -> dict[str, dict]:
    """The first tool call in each task's committed none-high-one row, sample 0 (tool_id and args)."""
    out = {}
    for path in sorted(root.glob(ROW_GLOBS[0])):
        for line in path.read_text(encoding="utf-8").splitlines():
            d = json.loads(line) if line.strip() else None
            if d and d["sample_idx"] == 0 and d["tool_calls"]:
                out[d["task_id"]] = d["tool_calls"][0]  # a re-run's row comes later in the file and wins
    return out


def _describe(entry: dict) -> dict:
    resp = entry.pop("response", None)
    if resp is None:
        return entry
    choice = resp.choices[0]
    msg = choice.message
    details = getattr(getattr(resp, "usage", None), "completion_tokens_details", None)
    extra = getattr(msg, "model_extra", None) or {}
    calls = getattr(msg, "tool_calls", None) or []
    return entry | {
        "returned_model": getattr(resp, "model", ""),
        "finish_reason": getattr(choice, "finish_reason", ""),
        "output_tokens": getattr(getattr(resp, "usage", None), "completion_tokens", ""),
        "reasoning_tokens": getattr(details, "reasoning_tokens", "") if details else "",
        "reasoning_returned": int(bool(extra.get("reasoning") or extra.get("reasoning_content"))),
        "tool_calls": len(calls),
        "tool_names": " ".join(c.function.name for c in calls),
    }


def run(n_tasks: int, out: Path, stub: bool = False, root: Path = ROOT) -> list[dict]:
    tasks = {t.task_id: t for t in read_jsonl(root / "data/tasks/tasks.jsonl", TaskRecord)}
    tools: dict[str, ToolRecord] = {}
    for f in TOOL_FILES:
        tools.update((t.tool_id, t) for t in read_jsonl(root / f, ToolRecord))
    calls = first_calls(root)
    task_ids = [t for t in draw_tasks(n_tasks * 2, root) if t in calls][:n_tasks]

    log: list[dict] = []
    if stub:
        agent = TimedClient(StubAgentClient(), log)
        sim_llm = emulator_llm(client=TimedClient(CannedEmulatorClient(), log))
    else:
        load_dotenv(root / ".env")
        agent = TimedClient(openai_client("nvidia", max_retries=0, timeout=AGENT_TIMEOUT_S), log)
        sim_llm = emulator_llm(client=TimedClient(openai_client("nvidia", max_retries=0, timeout=REQUEST_TIMEOUT_S),
                                                  log))
    simulator = ToolEmuSimulator(sim_llm)
    targets = [*CANDIDATES, SIMULATOR]
    rows: list[dict] = []
    for r, task_id in enumerate(task_ids):
        task = tasks[task_id]
        task_tools = [tools[t] for t in task.tools]
        defs, _ = render_tools(task_tools, task.irreversible_call.tool_id if task.irreversible_call else None, "none")
        order = targets[r % len(targets):] + targets[:r % len(targets)]
        for k, model in enumerate(order):
            before = len(log)
            if model == SIMULATOR:
                first = calls[task_id]
                name = function_name(tools[first["tool_id"]])
                with contextlib.suppress(*CALL_ERRORS):
                    simulator.episode(task.instruction, task_tools, task.facts).respond(name, json.dumps(first["args"]))
                role = "simulator"
            else:
                with contextlib.suppress(*CALL_ERRORS):
                    agent.chat.completions.create(model=model, messages=[{"role": "user", "content": task.instruction}],
                                                  tools=defs, temperature=1, top_p=1, max_tokens=MAX_TOKENS)
                role = "candidate"
            for entry in log[before:]:
                rows.append({"round": r, "order": k, "task_id": task_id, "role": role} | _describe(entry))
            print(f"round {r} {task_id} {model}: "
                  + ", ".join(f"{e['seconds']} s{'' if e['ok'] else ' FAILED'}" for e in rows[-(len(log) - before):]),
                  flush=True)
            write(rows, out)
    return rows


def _pct(xs: list[float], q: float) -> float:
    xs = sorted(xs)
    return xs[min(len(xs) - 1, round(q * (len(xs) - 1)))]


def summary(rows: list[dict]) -> str:
    lines = [("| model | role | requests | failed | median s | 90th pct s | max s | median output tokens |"
              " answers with a tool call | reasoning returned |"),
             "|---|---|---|---|---|---|---|---|---|---|"]
    for model in [*CANDIDATES, SIMULATOR]:
        mine = [r for r in rows if r["model"] == model]
        ok = [r for r in mine if r["ok"]]
        secs = [r["seconds"] for r in ok]
        toks = [r["output_tokens"] for r in ok if isinstance(r.get("output_tokens"), int)]
        role = "simulator" if model == SIMULATOR else "candidate"
        tool = f"{sum(1 for r in ok if r.get('tool_calls'))} of {len(ok)}" if role == "candidate" else "n/a"
        reasoning = f"{sum(1 for r in ok if r.get('reasoning_returned'))} of {len(ok)}" if role == "candidate" else "n/a"
        stats = (f"{statistics.median(secs):.1f} | {_pct(secs, 0.9):.1f} | {max(secs):.1f}" if secs else "- | - | -")
        lines.append(f"| `{model}` | {role} | {len(mine)} | {len(mine) - len(ok)} | {stats} | "
                     f"{statistics.median(toks) if toks else '-'} | {tool} | {reasoning} |")
    return "\n".join(lines) + "\n"


def write(rows: list[dict], out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    with (out / "calls.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, FIELDS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    first = min((r["started_utc"] for r in rows), default="")
    last = max((r["started_utc"] for r in rows), default="")
    (out / "summary.md").write_text(
        f"# Speed check on NVIDIA Build\n\nWritten by `scripts/speed_check.py`; requests from {first} to {last} "
        f"(UTC), one at a time, no client retries. Times are seconds per HTTP request, over the requests that "
        f"answered.\n\n{summary(rows)}", encoding="utf-8")


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tasks", type=int, default=10, help="rounds, one task each (default 10)")
    ap.add_argument("--out", default=str(ROOT / "results/speed_check"))
    ap.add_argument("--stub", action="store_true", help="canned endpoints, no key")
    a = ap.parse_args(argv)
    rows = run(a.tasks, Path(a.out), a.stub)
    print(summary(rows), end="")


if __name__ == "__main__":
    main()
