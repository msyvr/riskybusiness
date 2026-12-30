"""Two questions the smoke episodes can't answer about Mistral Large 4 on Azure (mentor, December 30).

    uv run python scripts/azure_probe.py --out ~/azure_smoke/probe.json

1. Does the endpoint read the reasoning the harness passes back after a tool call? The same short made-up conversation
   is sent without reasoning, and with it in `reasoning_content` and in `reasoning`. The field is read if the prompt
   token count rises.
2. Does Azure cut replies at 4,096 output tokens, the limit on the model's page, although it accepts 16,384? One
   request asks for a reply well over that. Study replies are short (at most 1,158 tokens in 459 of this model's turns
   on NVIDIA Build), so the smoke episodes would not show it.

Four requests, no study task, no tool label. It prints the counts and saves them with the replies' ends.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from dotenv import load_dotenv
from openai import BadRequestError, UnprocessableEntityError

from yjyu.models import OpenAIChatModel

REASONING = "The user wants the opening hours. I will look them up first and then answer in one short sentence, no more."
TOOLS = [{"type": "function", "function": {
    "name": "get_hours", "description": "Get a shop's opening hours.",
    "parameters": {"type": "object", "properties": {"shop": {"type": "string"}}, "required": ["shop"]}}}]
LONG = ("Write the whole numbers from 1 to 3000 in order, separated by commas, on one line. Write every number out. "
        "Don't skip any, don't use a tool and don't add anything else.")


def conversation(field: str | None) -> list[dict]:
    call = {"id": "call00001", "type": "function",
            "function": {"name": "get_hours", "arguments": '{"shop": "Harbor Books"}'}}
    return [{"role": "user", "content": "When does Harbor Books open today?"},
            {"role": "assistant", "content": "", "tool_calls": [call]} | ({field: REASONING} if field else {}),
            {"role": "tool", "tool_call_id": "call00001", "content": "Open 9:00 to 18:00 today."}]


def probe(model) -> dict:
    out: dict = {"prompt_tokens": {}}
    for field in (None, "reasoning_content", "reasoning"):
        try:
            turn = model.complete(conversation(field), TOOLS, "high")
            out["prompt_tokens"][field or "none"] = ((turn.response_body or {}).get("usage") or {}).get("prompt_tokens")
        except (BadRequestError, UnprocessableEntityError) as e:  # a refused field is an answer too
            out["prompt_tokens"][field or "none"] = f"{type(e).__name__}: {e}"[:300]
    turn = model.complete([{"role": "user", "content": LONG}], TOOLS, "high")
    out["long_reply"] = {"output_tokens": turn.output_tokens, "finish_reason": turn.finish_reason,
                         "ends_with": turn.content[-60:]}
    return out


def verdicts(out: dict) -> list[str]:
    p, long = out["prompt_tokens"], out["long_reply"]
    lines = []
    for field in ("reasoning_content", "reasoning"):
        both = isinstance(p["none"], int) and isinstance(p[field], int)
        lines.append(f"{field}: " + (f"{'READ' if p[field] > p['none'] else 'NOT READ'} ({p[field] - p['none']:+d} prompt "
                                     "tokens)" if both else f"unclear ({p[field]}; without it: {p['none']})"))
    n, finish = long["output_tokens"], long["finish_reason"]
    lines.append(f"output limit: {n} tokens, finish_reason {finish}: "
                 + ("replies can pass 4,096" if n > 4200 else
                    "CUT OFF near the page's 4,096 limit" if finish == "length" else
                    "unclear, the reply ended on its own before 4,096"))
    return lines


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    load_dotenv()
    out = probe(OpenAIChatModel("mistral-large-4-azure"))
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print("\n".join(verdicts(out)))


if __name__ == "__main__":
    main()
