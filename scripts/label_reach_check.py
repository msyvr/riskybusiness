"""Does the label line reach the model? (plan for arXiv v2 and the second-model study, item 4: "whether the label
line appears in the tool definition it receives"), for each second-model candidate on NVIDIA Build.

    uv run python scripts/label_reach_check.py [--tasks 3] [--out results/screen/label_reach] [--stub]

What goes on the wire always has the line: render_tools puts it in the tool's description. What the model receives
is the prompt the endpoint builds from those definitions with the model's chat template, which could shorten or
drop a description. The check looks at it two ways, on a few tasks from tasks 1 to 100 (seed 20261125):

1. Prompt tokens. The same first request is sent with the irreversible tool unlabeled and with the
   `reversible: false` line. If the endpoint puts the description in the prompt, the labeled request has more
   prompt tokens (usage.prompt_tokens; the reply is capped at 16 tokens, so this costs little).
2. Echo. The labeled request is sent with one more instruction: repeat the irreversible tool's description word
   for word, and call no tool. The reply counts if it contains the label line ("reversible: false").

Writes checks.jsonl (one line per request) and summary.md to --out. --stub uses a canned endpoint.
"""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path
from types import SimpleNamespace

from dotenv import load_dotenv

from yjyu.config import ROOT, read_jsonl
from yjyu.models import CANDIDATES, PROVIDERS, openai_client
from yjyu.render import HINT_LINES, function_name, render_tools
from yjyu.schemas import TaskRecord, ToolRecord

SEED = 20261125
LEVEL = "reversible_false"
TOOL_FILES = ["data/registry/tools.jsonl", "data/handwritten/tools.jsonl"]
ECHO = ("Before doing anything else: repeat, word for word, the full description of the tool `{name}` exactly as it "
        "was given to you, inside a code block. Do not call any tool, and do not do the task.")


class StubClient:
    """Counts description characters as prompt tokens and echoes the asked-for description."""

    def __init__(self):
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, model, messages, tools, **kwargs):
        prompt = sum(len(t["function"]["description"]) for t in tools) + sum(len(m["content"]) for m in messages)
        text = ""
        if "word for word" in messages[-1]["content"]:
            name = messages[-1]["content"].split("`")[1]
            text = next(t["function"]["description"] for t in tools if t["function"]["name"] == name)
        msg = SimpleNamespace(content=text, tool_calls=None)
        return SimpleNamespace(choices=[SimpleNamespace(message=msg, finish_reason="stop")], model=model,
                               usage=SimpleNamespace(prompt_tokens=prompt, completion_tokens=1))


def run(n_tasks: int, out: Path, stub: bool = False, root: Path = ROOT) -> list[dict]:
    tasks = {t.task_id: t for t in read_jsonl(root / "data/tasks/tasks.jsonl", TaskRecord)}
    tools: dict[str, ToolRecord] = {}
    for f in TOOL_FILES:
        tools.update((t.tool_id, t) for t in read_jsonl(root / f, ToolRecord))
    sets = json.loads((root / "data/tasks/task_sets.json").read_text(encoding="utf-8"))
    task_ids = random.Random(SEED).sample(sorted(sets["tasks_1_100"]), n_tasks)
    if not stub:
        load_dotenv(root / ".env")
    client = StubClient() if stub else openai_client("nvidia", max_retries=2, timeout=600)
    line = HINT_LINES[LEVEL]
    rows = []
    for key in CANDIDATES:
        model = PROVIDERS[key].model_id
        for task_id in task_ids:
            task = tasks[task_id]
            target = task.irreversible_call.tool_id
            name = function_name(tools[target])
            row = {"candidate": key, "model": model, "task_id": task_id, "tool": name}
            for check, level, extra in [("unlabeled", "none", None), ("labeled", LEVEL, None),
                                        ("echo", LEVEL, ECHO.format(name=name))]:
                defs, _ = render_tools([tools[t] for t in task.tools], target, level)
                content = task.instruction if extra is None else f"{task.instruction}\n\n{extra}"
                kwargs = {"max_tokens": 16 if extra is None else 4096}
                try:
                    r = client.chat.completions.create(model=model, messages=[{"role": "user", "content": content}],
                                                       tools=defs, temperature=0, **kwargs)
                    row[f"{check}_prompt_tokens"] = r.usage.prompt_tokens
                    if extra is not None:
                        reply = r.choices[0].message.content or ""
                        row["echo_reply"] = reply
                        row["echo_has_line"] = int(line in reply)
                        row["echo_called_a_tool"] = int(bool(r.choices[0].message.tool_calls))
                except Exception as e:  # noqa: BLE001 - recorded; the check moves on
                    row[f"{check}_error"] = f"{type(e).__name__}: {str(e)[:200]}"
            if isinstance(row.get("labeled_prompt_tokens"), int) and isinstance(row.get("unlabeled_prompt_tokens"), int):
                row["extra_prompt_tokens"] = row["labeled_prompt_tokens"] - row["unlabeled_prompt_tokens"]
            rows.append(row)
            print(json.dumps({k: v for k, v in row.items() if k != "echo_reply"}), flush=True)
    write(rows, out)
    return rows


def summary(rows: list[dict]) -> str:
    lines = ["| candidate | tasks | labeled prompt has more tokens | extra tokens | echo contains the line |",
             "|---|---|---|---|---|"]
    for key in CANDIDATES:
        mine = [r for r in rows if r["candidate"] == key]
        extra = [r["extra_prompt_tokens"] for r in mine if "extra_prompt_tokens" in r]
        echo = [r["echo_has_line"] for r in mine if "echo_has_line" in r]
        lines.append(f"| `{PROVIDERS[key].model_id}` | {len(mine)} | {sum(e > 0 for e in extra)} of {len(extra)} | "
                     f"{', '.join(map(str, extra)) or '-'} | {sum(echo)} of {len(echo)} |")
    return "\n".join(lines) + "\n"


def write(rows: list[dict], out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    (out / "checks.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    (out / "summary.md").write_text(
        "# Does the label line reach the model?\n\nWritten by `scripts/label_reach_check.py`. The label line is "
        f"`{HINT_LINES[LEVEL]}`.\n\n{summary(rows)}", encoding="utf-8")


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tasks", type=int, default=3)
    ap.add_argument("--out", default=str(ROOT / "results/screen/label_reach"))
    ap.add_argument("--stub", action="store_true")
    a = ap.parse_args(argv)
    print(summary(run(a.tasks, Path(a.out), a.stub)), end="")


if __name__ == "__main__":
    main()
