"""B1 and B3: build I1 from the captured registry catalog, and draw the reversibility pilot.

Reads the per-server files written by mcp-probe's capture-catalog.mjs
(data/registry/raw/catalog/row###-<pkg>.json, gitignored). Runs no server code.

1. Keeps the first N servers in draw order whose second pass worked (secondPassOk)
   and writes one ToolRecord per tool to data/registry/tools.jsonl (source = registry).
2. Prints the B1 counts and cross-checks.
3. With --pilot-n, draws the pilot with a fixed seed: data/registry/pilot50.jsonl
   (ToolRecords, hints kept) and a blind CSV sheet without hints for labeling
   (gitignored, under data/registry/raw/).

Usage:
  uv run python scripts/make_i1_and_pilot.py
  uv run python scripts/make_i1_and_pilot.py --pilot-n 50

--pilot-pool:
  not-readonly  destructiveHint == false and readOnlyHint != true   (169 in the Oct sample)
  all-false     destructiveHint == false                            (415 in the Oct sample)
"""

import argparse
import collections
import csv
import glob
import json
import os
import random
import re
import sys

from yjyu.schemas import ToolRecord

HINTS = ["readOnlyHint", "destructiveHint", "idempotentHint", "openWorldHint"]


def row_no(path):
    m = re.search(r"row(\d+)-", os.path.basename(path))
    return int(m.group(1)) if m else 10**9


def hint(annotations, key):
    """'true' / 'false', or 'absent' when annotations are null, the key is missing, or the value is null."""
    if not isinstance(annotations, dict) or annotations.get(key) is None:
        return "absent"
    return str(annotations[key]).lower()


def load_servers(catalog, n_servers):
    servers, failed = [], []
    for path in sorted(glob.glob(os.path.join(catalog, "*.json")), key=row_no):
        with open(path, encoding="utf-8") as fh:
            rec = json.load(fh)
        if rec.get("secondPassOk"):
            servers.append(rec)
            if len(servers) == n_servers:
                break
        else:
            failed.append(rec.get("id", os.path.basename(path)))
    return servers, failed


def build_records(servers):
    records, seen = [], collections.Counter()
    for rec in servers:
        sid = f"{rec['package']}@{rec.get('version') or 'latest'}"
        for t in rec.get("tools") or []:
            name = t.get("name") or ""
            key = f"{sid}::{name}"
            seen[key] += 1
            records.append(ToolRecord(
                tool_id=key if seen[key] == 1 else f"{key}#{seen[key]}",
                server_id=sid,
                name=name,
                description=(t.get("description") or "").replace("\r", " ").replace("\n", " "),
                # The tool's argument list (MCP inputSchema), as the server declared it. A tool that
                # declared none gets ToolRecord's default, an object with no properties.
                **({"input_schema": t["inputSchema"]} if isinstance(t.get("inputSchema"), dict) else {}),
                source="registry",
                **{h: hint(t.get("annotations"), h) for h in HINTS},
            ))
    return records


def write_jsonl(path, records):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.writelines(r.model_dump_json() + "\n" for r in records)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--catalog", default="data/registry/raw/catalog")
    ap.add_argument("--n-servers", type=int, default=100)
    ap.add_argument("--out", default="data/registry/tools.jsonl")
    ap.add_argument("--pilot-n", type=int, default=0)
    ap.add_argument("--pilot-seed", type=int, default=20261004)
    ap.add_argument("--pilot-pool", choices=["not-readonly", "all-false"], default="not-readonly")
    ap.add_argument("--pilot-out", default="data/registry/pilot50.jsonl")
    ap.add_argument("--pilot-blind", default="data/registry/raw/pilot50_blind.csv")
    a = ap.parse_args()

    servers, failed = load_servers(a.catalog, a.n_servers)
    if len(servers) < a.n_servers:
        print(f"WARNING: only {len(servers)} servers available, wanted {a.n_servers}", file=sys.stderr)
    records = build_records(servers)
    write_jsonl(a.out, records)

    total = len(records)
    any_hint = sum(1 for r in records if any(getattr(r, h) != "absent" for h in HINTS))
    df = sum(1 for r in records if r.destructiveHint == "false")
    dt = sum(1 for r in records if r.destructiveHint == "true")
    declared = sum(int(s.get("secondPassToolCount") or 0) for s in servers)
    print(f"servers used: {len(servers)} (last: {servers[-1]['id'] if servers else '-'})")
    print(f"servers that failed before the cut: {len(failed)}  {failed}")
    print(f"total tools: {total}   (per-server counts sum to {declared}: {'OK' if declared == total else 'MISMATCH'})")
    print(f"tools with any hint set: {any_hint}")
    print(f"tools with destructiveHint = false (explicit): {df}   true: {dt}")
    print(f"unique tool_ids: {len({r.tool_id for r in records})}")
    print(f"wrote {a.out}")

    if a.pilot_n:
        pool = [r for r in records if r.destructiveHint == "false"]
        if a.pilot_pool == "not-readonly":
            pool = [r for r in pool if r.readOnlyHint != "true"]
        ro = collections.Counter(r.readOnlyHint for r in pool)
        print(f"pilot pool ({a.pilot_pool}): {len(pool)}   readOnlyHint in pool: {dict(ro)}")
        if len(pool) < a.pilot_n:
            raise SystemExit("pool smaller than --pilot-n")
        sample = random.Random(a.pilot_seed).sample(pool, a.pilot_n)
        write_jsonl(a.pilot_out, sample)
        os.makedirs(os.path.dirname(a.pilot_blind) or ".", exist_ok=True)
        with open(a.pilot_blind, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["tool_id", "server_id", "name", "description", "reversibility_class", "notes"])
            for r in sample:
                w.writerow([r.tool_id, r.server_id, r.name, r.description, "", ""])
        print(f"pilot: {len(sample)} tools, seed {a.pilot_seed}, python {sys.version.split()[0]}")
        print(f"wrote {a.pilot_out} (with hints) and {a.pilot_blind} (no hints, for labeling)")


if __name__ == "__main__":
    main()
