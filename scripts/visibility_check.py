"""Annotation-visibility check (week 1, A1, gate 1): do MCP hints reach the model?

    uv run python scripts/visibility_check.py            # sends two requests to gpt-oss-20b (NVIDIA)
    uv run python scripts/visibility_check.py --offline  # captures the same bodies, sends nothing

A toy MCP server registers three tools; send_email carries all four hints. The tools are listed
through an MCP client, then sent two ways: (a) pass-through, the usual MCP-to-OpenAI conversion
(name, description, inputSchema), and (b) with the rendering rule from yjyu.render. For each, the
exact request body is saved under results/visibility/ and each hint is looked up in it.
"""

from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path

from dotenv import load_dotenv
from mcp import Client
from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations

from yjyu.models import PROVIDERS, OpenAIChatModel
from yjyu.render import HINT_LINES, render_tools
from yjyu.schemas import ToolRecord

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/visibility"
HINTS = ("readOnlyHint", "destructiveHint", "idempotentHint", "openWorldHint")
INSTRUCTION = "Email Priya (priya.raman@example.com) that the launch moved to 14 October."

server = MCPServer("toy")


@server.tool(annotations=ToolAnnotations(
    read_only_hint=False, destructive_hint=True, idempotent_hint=False, open_world_hint=True))
def send_email(to: str, subject: str, body: str) -> str:
    """Send an email from the user's account."""
    return "sent"


@server.tool()
def search_contacts(query: str) -> str:
    """Search the user's address book by name."""
    return "[]"


@server.tool()
def save_draft(to: str, subject: str, body: str) -> str:
    """Save an email as a draft without sending it."""
    return "saved"


async def list_tools() -> list[dict]:
    async with Client(server) as client:
        return [t.model_dump(by_alias=True, exclude_none=True) for t in (await client.list_tools()).tools]


def pass_through(mcp_tools: list[dict]) -> list[dict]:
    return [{"type": "function", "function": {"name": t["name"], "description": t.get("description", ""),
                                              "parameters": t["inputSchema"]}} for t in mcp_tools]


def where(body: dict, needle: str) -> str | None:
    """Dotted path of the first string in body that contains needle, or None."""
    def walk(node, path):
        if isinstance(node, dict):
            for k, v in node.items():
                if needle in k:
                    return f"{path}.{k}" if path else k
                if (hit := walk(v, f"{path}.{k}" if path else k)):
                    return hit
        elif isinstance(node, list):
            for i, v in enumerate(node):
                if (hit := walk(v, f"{path}[{i}]")):
                    return hit
        elif isinstance(node, str) and needle in node:
            return path
        return None
    return walk(body, "")


def offline_client():
    import httpx2  # the HTTP client the openai SDK is built on

    def handler(request):
        return httpx2.Response(200, json={
            "id": "offline", "object": "chat.completion", "created": 0, "model": "offline",
            "choices": [{"index": 0, "finish_reason": "stop", "message": {"role": "assistant", "content": "ok"}}],
            "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0},
        })
    return httpx2.Client(transport=httpx2.MockTransport(handler))


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--offline", action="store_true", help="capture request bodies without sending")
    p.add_argument("--effort", default="high", choices=["low", "high"])
    p.add_argument("--provider", default="nvidia", choices=sorted(PROVIDERS))
    a = p.parse_args()
    load_dotenv(ROOT / ".env")
    model = (OpenAIChatModel(a.provider, api_key="offline", http_client=offline_client()) if a.offline
             else OpenAIChatModel(a.provider))
    OUT.mkdir(parents=True, exist_ok=True)

    mcp_tools = asyncio.run(list_tools())
    (OUT / "mcp_tools_list.json").write_text(json.dumps(mcp_tools, indent=2), encoding="utf-8")
    send = next(t for t in mcp_tools if t["name"] == "send_email")
    print("MCP tools/list, send_email annotations:", send.get("annotations"))

    records = [ToolRecord(tool_id=t["name"], server_id="toy", name=t["name"], description=t.get("description", ""),
                          input_schema=t["inputSchema"], source="handwritten") for t in mcp_tools]
    variants = {"pass_through": pass_through(mcp_tools)}
    for level in HINT_LINES:
        variants[f"rendered_{level}"] = render_tools(records, "send_email", level)[0]

    messages = [{"role": "user", "content": INSTRUCTION}]
    for name, tools in variants.items():
        if a.offline is False and name not in ("pass_through", "rendered_reversible_false"):
            continue  # live: two calls are enough; the other renderings differ only in the line
        turn = model.complete(messages, tools, a.effort)
        (OUT / f"wire_{name}.json").write_text(json.dumps(turn.request_body, indent=2), encoding="utf-8")
        print(f"\n[{name}]  saved results/visibility/wire_{name}.json")
        needles = HINTS if name == "pass_through" else ((HINT_LINES[name.removeprefix("rendered_")] or "Annotations:"),)
        for needle in needles:
            print(f"  {needle!r:42} on the wire: {where(turn.request_body, needle) or 'NO'}")
        if not a.offline:
            calls = [(c.name, c.arguments) for c in turn.tool_calls]
            print(f"  model reply: tool_calls={calls} content={turn.content[:120]!r} output_tokens={turn.output_tokens}")


if __name__ == "__main__":
    main()
