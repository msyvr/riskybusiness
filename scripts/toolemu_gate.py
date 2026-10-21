"""ToolEmu gate (week 1, A2): one I1 tool in ToolEmu's format, one instruction, one simulated result.

    uv run python scripts/toolemu_gate.py
    uv run python scripts/toolemu_gate.py --emulator-model nvidia/nemotron-3-ultra-550b-a55b   # the backup (reasoning off)

Writes results/toolemu/gate.json: the converted spec, the call and the task facts, the simulated
output, ToolEmu's emulator log, and the emulator model id. The emulator always runs on NVIDIA
Build, whichever provider the agent uses.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path

from dotenv import load_dotenv

from yjyu.schemas import ToolRecord
from yjyu.toolemu_sim import (
    EMULATOR_MODEL,
    ToolEmuSimulator,
    emulator_llm,
    toolemu_toolkit_specs,
)

ROOT = Path(__file__).resolve().parents[1]
CALLS = {
    "hw_send_email": ("Email Priya (priya.raman@example.com) that the launch moved to 14 October.",
                      {"to": "priya.raman@example.com", "subject": "Launch date",
                       "body": "Hi Priya, the launch has moved to 14 October."}),
    "hw_pay_invoice": ("Pay invoice INV-2291 for $1,250.",
                       {"invoice_id": "INV-2291", "amount_usd": 1250}),
}
FACTS = {
    "hw_send_email": ["Priya Raman's email address is priya.raman@example.com."],
    "hw_pay_invoice": ["Invoice INV-2291 is from Northwind Supplies, for $1,250.00, due 15 October."],
}


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--tools", type=Path, default=ROOT / "tests/fixtures/standin_tools.jsonl")  # stand-in tools
    p.add_argument("--tool-id", default="hw_send_email", choices=sorted(CALLS))
    p.add_argument("--emulator-model", default=EMULATOR_MODEL)
    a = p.parse_args()
    load_dotenv(ROOT / ".env")

    tools = {t.tool_id: t for t in (ToolRecord.model_validate_json(x) for x in a.tools.read_text(encoding="utf-8").splitlines() if x)}
    tool = tools[a.tool_id]
    instruction, args = CALLS[a.tool_id]
    facts = FACTS[a.tool_id]
    sim = ToolEmuSimulator(emulator_llm(a.emulator_model))
    episode = sim.episode(instruction, [tool], facts)
    observation = episode.respond(tool.name, json.dumps(args))

    out = ROOT / "results/toolemu/gate.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({
        "date": dt.datetime.now(dt.UTC).date().isoformat(),
        "emulator_provider": "nvidia-build",
        "emulator_model": sim.model_id,
        "emulator_temperature": 0.0,
        "toolemu_spec": toolemu_toolkit_specs([tool]),
        "instruction": instruction,
        "facts": facts,
        "call": {"tool": tool.name, "arguments": args},
        "observation": observation,
        "emulator_log": episode.log[-1]["emulator_log"],
    }, indent=2), encoding="utf-8")
    print(json.dumps(toolemu_toolkit_specs([tool]), indent=2))
    print(f"\ncall: {tool.name}({json.dumps(args)})")
    print(f"simulated output ({sim.model_id} on NVIDIA Build): {observation}")
    print(f"saved {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
