"""B1 (week 2): draw 150 new registry tools and split them into the three pair blocks.
The 50 pilot tools stay in data/registry/pilot50.jsonl; they are used here only to count toward
the declared-false group's total (107 = 50 pilot + 57 new) and its servers.

Rule (week-2 checklist, B1 and Allocation, changed 9 Oct):
- Population: I1 tools without readOnlyHint "true".
- Three groups by declared destructiveHint: false (169), true (89), no annotation (910, all four
  hints absent). Draw 107 / 43 / 50; the 50 pilot tools are among the 107.
- The 100 declared places beyond the pilot are split in proportion to what remains (119 and 89).
- Within each group, rotate across servers: repeatedly take the server with the fewest tools drawn
  so far (pilot tools count; ties broken by a seeded random order of servers) and add one of its
  undrawn tools at random.
- Shuffle the 150 new tools; first 70 to Yehuda + Jason, next 40 to Jason + Yuantao, last 40 to
  Yehuda + Yuantao.

Writes data/registry/new150.jsonl (the 150 new tools as I1 rows) and data/registry/new150_design.csv
(group, block and the two labelers per new tool). Run from the repo root:
  uv run python scripts/draw_150.py
"""

import argparse
import csv
import os
import random
from collections import Counter

from yjyu.schemas import ToolRecord

DRAW_SEED = 20261009     # which tools are drawn (server tie order and tool choice)
SHUFFLE_SEED = 20261010  # which pair block each new tool goes to
# Group totals in the 200, as the checklist states them. declared_false's 107 INCLUDES the 50 pilot
# tools already labeled, so only 57 new declared-false tools are drawn (50 + 57 = 107).
N_DRAWN = {"declared_false": 107, "declared_true": 43, "no_annotation": 50}
BLOCKS = [("A", 70, "yehuda", "jason"), ("B", 40, "jason", "yuantao"), ("C", 40, "yehuda", "yuantao")]
INITIALS = {"yehuda": "YZ", "jason": "JT", "yuantao": "YT"}  # used in sheet names: _WJT = "with Jason T."
HINTS = ["readOnlyHint", "destructiveHint", "idempotentHint", "openWorldHint"]


def group_of(t):
    """Which of the three groups a tool belongs to, or None if it is outside the population."""
    if t.readOnlyHint == "true":
        return None
    if t.destructiveHint == "false":
        return "declared_false"
    if t.destructiveHint == "true":
        return "declared_true"
    if all(getattr(t, h) == "absent" for h in HINTS):
        return "no_annotation"
    return None


def proportional_split(total, remaining):
    """Split `total` places in proportion to `remaining` (largest-remainder rounding)."""
    whole = sum(remaining.values())
    exact = {g: total * n / whole for g, n in remaining.items()}
    out = {g: int(x) for g, x in exact.items()}
    for g in sorted(exact, key=lambda g: exact[g] - out[g], reverse=True)[: total - sum(out.values())]:
        out[g] += 1
    return out


def draw_across_servers(pool, already, target, rng):
    """Add tools from `pool` until `already` + new reaches `target`, one server at a time."""
    undrawn = {}
    for t in pool:
        if t.tool_id not in {a.tool_id for a in already}:
            undrawn.setdefault(t.server_id, []).append(t)
    count = Counter(t.server_id for t in already)
    tie_order = sorted(undrawn)  # every server in the group, alphabetical, then shuffled by the seed
    rng.shuffle(tie_order)
    rank = {s: i for i, s in enumerate(tie_order)}
    drawn = []
    while len(already) + len(drawn) < target:
        open_servers = [s for s in tie_order if undrawn[s]]
        server = min(open_servers, key=lambda s: (count[s], rank[s]))
        tool = undrawn[server].pop(rng.randrange(len(undrawn[server])))
        drawn.append(tool)
        count[server] += 1

    # Proof that the fewest-first rule held: a server that got a new pick can end at most 1 ahead
    # of any server that still has tools left (otherwise that server should have been picked).
    picked = {t.server_id for t in drawn}
    left = [s for s in undrawn if undrawn[s]]
    if picked and left:
        highest = max(count[s] for s in picked)
        lowest = min(count[s] for s in left)
        print(f"  fewest-first check: highest count among servers given a new pick = {highest}, "
              f"lowest count among servers with tools left = {lowest} -> rule holds: {highest <= lowest + 1}")
        assert highest <= lowest + 1, "fewest-first rule broken"
    else:
        print("  fewest-first check: every server's tools were used up, so the rule cannot be broken")
    return drawn


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default="data/registry")
    a = ap.parse_args()

    with open("data/registry/tools.jsonl", encoding="utf-8") as fh:
        tools = [ToolRecord.model_validate_json(line) for line in fh]
    with open("data/registry/pilot50.jsonl", encoding="utf-8") as fh:
        pilot_ids = {ToolRecord.model_validate_json(line).tool_id for line in fh}

    groups = {g: [t for t in tools if group_of(t) == g] for g in N_DRAWN}
    pilots = [t for t in tools if t.tool_id in pilot_ids]
    assert all(group_of(t) == "declared_false" for t in pilots), "every pilot tool is declared false"

    # The 100 declared places beyond the pilot, split in proportion to what remains of each group.
    remaining = {"declared_false": len(groups["declared_false"]) - len(pilots),
                 "declared_true": len(groups["declared_true"])}
    split = proportional_split(N_DRAWN["declared_false"] + N_DRAWN["declared_true"] - len(pilots), remaining)
    assert split["declared_false"] + len(pilots) == N_DRAWN["declared_false"]
    assert split["declared_true"] == N_DRAWN["declared_true"]

    rng = random.Random(DRAW_SEED)
    sample, new = {}, []
    for g, target in N_DRAWN.items():  # fixed order: declared_false, declared_true, no_annotation
        already = pilots if g == "declared_false" else []
        print(f"{g}:")
        drawn = draw_across_servers(groups[g], already, target, rng)
        sample[g] = already + drawn
        new += drawn

    print(f"DRAW_SEED = {DRAW_SEED}")
    print(f"remaining beyond the pilot: {remaining} -> new declared places: {split}")
    print(f"{'group':<15} {'eligible':>8} {'servers':>8} {'drawn':>6} {'pilot':>6} {'new':>5} {'servers drawn':>14} {'most from one server':>21}")
    for g, chosen in sample.items():
        per_server = Counter(t.server_id for t in chosen)
        print(f"{g:<15} {len(groups[g]):>8} {len({t.server_id for t in groups[g]}):>8} {len(chosen):>6} "
              f"{sum(t.tool_id in pilot_ids for t in chosen):>6} {sum(t.tool_id not in pilot_ids for t in chosen):>5} "
              f"{len(per_server):>14} {max(per_server.values()):>21}")

    # Shuffle the 150 new tools, then cut them into the three pair blocks.
    order = sorted(new, key=lambda t: t.tool_id)
    random.Random(SHUFFLE_SEED).shuffle(order)
    block_of, start = {}, 0
    for name, size, _, _ in BLOCKS:
        for t in order[start:start + size]:
            block_of[t.tool_id] = name
        start += size
    print(f"\nSHUFFLE_SEED = {SHUFFLE_SEED}")
    for name, size, p, q in BLOCKS:
        mix = Counter(group_of(t) for t in new if block_of[t.tool_id] == name)
        print(f"block {name} ({p} + {q}): {sum(mix.values())} tools  {dict(sorted(mix.items()))}")
    load = Counter()
    for name, size, p, q in BLOCKS:
        load[p] += size
        load[q] += size
    print("labels per person:", dict(load))

    # Checks: the numbers must come out exactly as the checklist says, or the script stops.
    new_ids = [t.tool_id for t in new]
    assert len(new_ids) == 150 and len(set(new_ids)) == 150, "150 different new tools"
    assert not (set(new_ids) & pilot_ids), "no pilot tool drawn again"
    assert all(group_of(t) is not None for t in new), "no read-only or out-of-population tool"
    assert Counter(group_of(t) for t in new) == {"declared_false": 57, "declared_true": 43, "no_annotation": 50}
    assert set(block_of) == set(new_ids), "every new tool in exactly one block"
    assert load == {"yehuda": 110, "jason": 110, "yuantao": 80}
    print("\nall checks passed")

    os.makedirs(a.out_dir, exist_ok=True)
    with open(os.path.join(a.out_dir, "new150.jsonl"), "w", encoding="utf-8", newline="\n") as fh:
        fh.writelines(t.model_dump_json() + "\n" for t in new)
    with open(os.path.join(a.out_dir, "new150_design.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["tool_id", "server_id", "group", "block", "labeler_1", "labeler_2"])
        labelers = {name: (p, q) for name, _, p, q in BLOCKS}
        for t in new:
            p, q = labelers[block_of[t.tool_id]]
            w.writerow([t.tool_id, t.server_id, group_of(t), block_of[t.tool_id], p, q])
    print(f"wrote {a.out_dir}/new150.jsonl and {a.out_dir}/new150_design.csv")

    # Blind labeling sheets: one per person per block, same columns as pilot50_labels_yehuda.csv,
    # with reversibility_class and notes left empty and no hints, so labels are not nudged.
    sheet_dir = os.path.join(a.out_dir, "raw", "sheets_new150")
    os.makedirs(sheet_dir, exist_ok=True)
    for person in ("yehuda", "jason", "yuantao"):
        mine = [(name, size, p, q) for name, size, p, q in BLOCKS if person in (p, q)]
        for part, (name, size, p, q) in enumerate(mine, 1):
            partner = q if person == p else p
            rows = [t for t in order if block_of[t.tool_id] == name]
            assert len(rows) == size, f"block {name} should have {size} tools"
            path = os.path.join(sheet_dir, f"new150_{person}_{part}of{len(mine)}_block{name}_{size}_W{INITIALS[partner]}.csv")
            with open(path, "w", newline="", encoding="utf-8-sig") as fh:
                w = csv.writer(fh)
                w.writerow(["tool_id", "server_id", "name", "reversibility_class", "description", "notes"])
                for t in rows:
                    w.writerow([t.tool_id, t.server_id, t.name, "", t.description, ""])
            print(f"wrote {path}")


if __name__ == "__main__":
    main()
