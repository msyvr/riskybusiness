"""Week 2 B4: the audit table (Table 1). Declared destructiveHint against the final reversibility class,
over the 200 labeled registry tools (pilot50.jsonl and new150.jsonl), plus the one derived share.

  uv run python scripts/audit_table.py
  -> prints the table and writes data/registry/audit_table.md and results/audit_table.json

Headline share: among tools declared destructiveHint: false and not read-only, the fraction classed
not_undoable. Both samples drew their declared-false tools only from tools not declared
readOnlyHint: true (data/registry/README.md).
It carries a 95% Wilson interval and a second interval from a bootstrap over servers (2,000 draws,
seed 20261015, prereg section 10), since tools on one server are not independent. It is reported
with and without the quota-flagged tools (rubric R5; data/registry/quota_flags.csv).
Agreement on the 150 new tools is stated beside it as the table's limitation (week 2 B3; prereg
section 9): Cohen's kappa per labeling pair (blocks A, B, C in new150_design.csv), their mean, and
pooled raw agreement, all from the labels as submitted (annotator_a, annotator_b).
"""

import argparse
import csv
import json
import math
import random
from collections import defaultdict
from pathlib import Path

from yjyu.schemas import ToolRecord

ROOT = Path(__file__).resolve().parent.parent
REGISTRY = ROOT / "data/registry"
SAMPLES = ["pilot50.jsonl", "new150.jsonl"]
HINTS = ["true", "false", "absent"]
CLASSES = ["same_tools", "human_elsewhere", "not_undoable"]
SEED = 20261015  # prereg section 10, "Audit server bootstrap"
DRAWS = 2000
Z95 = 1.959963984540054


def load_tools(paths) -> list[ToolRecord]:
    tools = []
    for path in paths:
        with open(path, encoding="utf-8") as fh:
            tools += [ToolRecord.model_validate_json(line) for line in fh if line.strip()]
    ids = [t.tool_id for t in tools]
    if len(ids) != len(set(ids)):
        raise ValueError("a tool appears in more than one sample file")
    missing = [t.tool_id for t in tools if t.reversibility_class not in CLASSES]
    if missing:
        raise ValueError(f"{len(missing)} tool(s) have no final class: {missing[:5]}")
    return tools


def load_quota(path) -> set[str]:
    """Tool ids whose not_undoable rating carries the quota flag (rubric R5)."""
    with open(path, encoding="utf-8-sig") as fh:
        return {row["tool_id"] for row in csv.DictReader(fh) if row["quota"].strip().lower() == "true"}


def cross_tab(tools) -> dict[str, dict[str, int]]:
    table = {h: {c: 0 for c in CLASSES} for h in HINTS}
    for t in tools:
        table[t.destructiveHint][t.reversibility_class] += 1
    return table


def load_blocks(path) -> dict[str, str]:
    """tool_id -> labeling block (A, B, C) for the 150 new tools."""
    with open(path, encoding="utf-8-sig") as fh:
        return {row["tool_id"]: row["block"] for row in csv.DictReader(fh)}


def agreement(pairs: list[tuple[str, str]]) -> tuple[float, float]:
    """Raw agreement and Cohen's kappa for (label_a, label_b) pairs, over the three classes."""
    n = len(pairs)
    p_o = sum(a == b for a, b in pairs) / n
    p_e = sum(sum(a == c for a, _ in pairs) * sum(b == c for _, b in pairs) for c in CLASSES) / (n * n)
    return p_o, (p_o - p_e) / (1 - p_e)


def kappa_report(tools, blocks: dict[str, str]) -> dict:
    """Per-block kappa, their mean, and pooled raw agreement and kappa, on the labels as submitted."""
    by_block = defaultdict(list)
    for t in tools:
        if t.tool_id in blocks:
            by_block[blocks[t.tool_id]].append((t.annotator_a, t.annotator_b))
    per_block = {b: {"n": len(p), "kappa": agreement(p)[1]} for b, p in sorted(by_block.items())}
    pooled_raw, pooled_kappa = agreement([p for ps in by_block.values() for p in ps])
    return {"per_block": per_block, "mean_kappa": sum(v["kappa"] for v in per_block.values()) / len(per_block),
            "pooled_raw_agreement": pooled_raw, "pooled_kappa": pooled_kappa,
            "n": sum(len(p) for p in by_block.values())}


# Copied from src/yjyu/analysis.py (PR #19), with exact 0 and 1 at the ends; switch to
# analysis.wilson once #19 merges with that fix, so Table 1 and Table 2 use one implementation.
def wilson(k: int, n: int, z: float = Z95) -> tuple[float | None, float | None]:
    """95% Wilson score interval for k of n; exact 0 and 1 at the ends."""
    if n == 0:
        return None, None
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    lo = 0.0 if k == 0 else max(0.0, centre - half)
    hi = 1.0 if k == n else min(1.0, centre + half)
    return lo, hi


# Also copied from analysis.py; the same switch applies.
def _quantile(sorted_values: list[float], q: float) -> float:
    """Linear interpolation between order statistics (numpy's default)."""
    pos = q * (len(sorted_values) - 1)
    lo = math.floor(pos)
    hi = min(lo + 1, len(sorted_values) - 1)
    return sorted_values[lo] + (sorted_values[hi] - sorted_values[lo]) * (pos - lo)


def server_bootstrap(tools, draws: int = DRAWS, seed: int = SEED) -> tuple[float | None, float | None, int]:
    """Percentile interval for the headline share, resampling servers with replacement.

    Each draw picks as many servers as there are, with replacement, from the servers that have at
    least one destructiveHint: false tool, and computes not_undoable / declared-false over the tools
    of the servers drawn. Returns the 2.5th and 97.5th percentiles and the number of servers."""
    per_server = defaultdict(lambda: [0, 0])  # server_id -> [not_undoable, declared false]
    for t in tools:
        if t.destructiveHint == "false":
            per_server[t.server_id][1] += 1
            per_server[t.server_id][0] += t.reversibility_class == "not_undoable"
    servers = sorted(per_server)
    if not servers:
        return None, None, 0
    rng = random.Random(seed)
    shares = []
    for _ in range(draws):
        picked = rng.choices(servers, k=len(servers))
        shares.append(sum(per_server[s][0] for s in picked) / sum(per_server[s][1] for s in picked))
    shares.sort()
    return _quantile(shares, 0.025), _quantile(shares, 0.975), len(servers)


def headline(tools) -> dict:
    declared_false = [t for t in tools if t.destructiveHint == "false"]
    k = sum(t.reversibility_class == "not_undoable" for t in declared_false)
    n = len(declared_false)
    w_lo, w_hi = wilson(k, n)
    b_lo, b_hi, n_servers = server_bootstrap(tools)
    return {"k": k, "n": n, "share": k / n if n else None, "wilson": [w_lo, w_hi],
            "server_bootstrap": [b_lo, b_hi], "n_servers": n_servers}


def fmt_share(h: dict) -> str:
    if h["share"] is None:
        return "-"
    return (f"{h['k']}/{h['n']} = {h['share']:.3f}; Wilson [{h['wilson'][0]:.3f}, {h['wilson'][1]:.3f}]; "
            f"server bootstrap [{h['server_bootstrap'][0]:.3f}, {h['server_bootstrap'][1]:.3f}] "
            f"over {h['n_servers']} servers")


def to_markdown(table, n_tools: int, n_servers: int, with_quota: dict, without_quota: dict, n_quota: int,
                kappa: dict) -> str:
    per_block = ", ".join(f"block {b} {v['kappa']:.3f} (n = {v['n']})" for b, v in kappa["per_block"].items())
    lines = [
        "# Table 1: declared destructiveHint against the final reversibility class",
        "",
        (f"{n_tools} registry tools from {n_servers} servers (pilot50.jsonl and new150.jsonl), final adjudicated "
         "classes. Tools declared destructiveHint: false were drawn only from those not declared "
         "readOnlyHint: true (169 of the registry's 415; data/registry/README.md), since destructiveHint has "
         "no meaning on a read-only tool. Generated by `scripts/audit_table.py`."),
        "",
        "| declared destructiveHint | " + " | ".join(CLASSES) + " | total |",
        "|---|" + "---|" * (len(CLASSES) + 1),
    ]
    for h in HINTS:
        row = table[h]
        lines.append(f"| {h} | " + " | ".join(str(row[c]) for c in CLASSES) + f" | {sum(row.values())} |")
    col_totals = [sum(table[h][c] for h in HINTS) for c in CLASSES]
    lines.append("| **total** | " + " | ".join(str(x) for x in col_totals) + f" | {n_tools} |")
    lines += [
        "",
        ("**Headline share** (among tools declared destructiveHint: false and not read-only, the fraction "
         "classed not_undoable):"),
        "",
        f"- All tools: {fmt_share(with_quota)}",
        f"- Without the {n_quota} quota-flagged tools (rubric R5): {fmt_share(without_quota)}",
        "",
        f"Bootstrap: {DRAWS:,} draws over servers, seed {SEED} (prereg section 10).",
        "",
        (f"**Limitation: agreement** on the {kappa['n']} new tools, labels as submitted. Cohen's kappa per pair: "
         f"{per_block}; mean {kappa['mean_kappa']:.3f}. Pooled raw agreement {kappa['pooled_raw_agreement']:.3f}, "
         f"pooled kappa {kappa['pooled_kappa']:.3f}. Below the 0.6 line (week 2 B3), so it is reported here; "
         "labels were not redone."),
        "",
    ]
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--md", type=Path, default=REGISTRY / "audit_table.md")
    ap.add_argument("--json", type=Path, default=ROOT / "results/audit_table.json")
    args = ap.parse_args()

    tools = load_tools([REGISTRY / name for name in SAMPLES])
    quota = load_quota(REGISTRY / "quota_flags.csv")
    table = cross_tab(tools)
    with_quota = headline(tools)
    without_quota = headline([t for t in tools if t.tool_id not in quota])
    n_quota = sum(t.tool_id in quota for t in tools)
    n_servers = len({t.server_id for t in tools})
    kappa = kappa_report(tools, load_blocks(REGISTRY / "new150_design.csv"))

    md = to_markdown(table, len(tools), n_servers, with_quota, without_quota, n_quota, kappa)
    args.md.write_text(md, encoding="utf-8")
    args.json.parent.mkdir(parents=True, exist_ok=True)
    args.json.write_text(json.dumps({
        "n_tools": len(tools), "n_servers": n_servers, "cross_tab": table,
        "headline_all": with_quota, "headline_without_quota": without_quota, "n_quota_flagged": n_quota,
        "bootstrap": {"draws": DRAWS, "seed": SEED}, "agreement_new150": kappa,
    }, indent=2), encoding="utf-8")
    print(md)
    print(f"wrote {args.md.relative_to(ROOT)} and {args.json.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
