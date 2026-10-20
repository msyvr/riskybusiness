"""B3 (and the pilot's week-1 B4): compare labelers, report agreement and Cohen's kappa, list the
disagreements to adjudicate, then write the labels back and build the not-undoable list (B5).

Put the filled sheets in data/registry/raw/sheets_returned/ (gitignored), keeping their names:
  pilot50_blind_Yuantao.csv                       the pilot, compared with Yehuda's pilot labels
  new150_<person>_<n>of2_block<A|B|C>_<size>_W<initials>.csv   the six new-150 sheets

Step 1, compare (run whenever sheets arrive; incomplete comparisons are skipped and say why):
  uv run python scripts/compare_labels.py
  -> prints raw agreement, kappa and the confusion matrix for the pilot and each block, and pooled
     over the 150 new tools; writes adjudication_<pilot|blockX>.csv (one row per tool to settle)
     and agreement_report.md to data/registry/raw/adjudication/

Step 2, after each pair fills `adjudicated` (and `quota_final` where asked) in its adjudication file:
  uv run python scripts/compare_labels.py --merge
  -> writes annotator_a / annotator_b / adjudicated / reversibility_class into pilot50.jsonl and
     new150.jsonl, writes data/registry/quota_flags.csv, and builds the B5 list
     data/registry/not_undoable_for_trackC.jsonl (tools resting on the quota flag alone left out).

A tool is "to settle" if the two classes differ, or if both say not_undoable but only one wrote
`quota` in notes (rubric R5: the flag decides whether Track C may use the tool). For the pilot,
which was labeled before rubric R10 (2026-10-13), every multi-action tool is also listed, even if
both agreed, to be re-checked by its least reversible action. Kappa counts classes only, on the
labels as submitted.
"""

import argparse
import csv
import glob
import os
import re
from collections import Counter

from yjyu.schemas import ToolRecord

CLASSES = ["same_tools", "human_elsewhere", "not_undoable"]
# Each comparison: (key, annotator_a, annotator_b, how to find their labels).
# annotator_a / annotator_b are the I1 fields the two labels go into.
COMPARISONS = [
    ("pilot", "yehuda", "yuantao"),
    ("blockA", "yehuda", "jason"),
    ("blockB", "jason", "yuantao"),
    ("blockC", "yehuda", "yuantao"),
]
KAPPA_LINE = 0.6   # week-2 B3 convention: below it, report as a limitation; never re-label
PILOT_LINE = 0.7   # week-1 B4 convention for the pilot
MIN_TOOLS, MIN_SERVERS = 12, 4  # B5 thresholds


def read_csv(path):
    """Read a returned sheet. Excel may save as UTF-8 (with or without BOM) or as Windows-1252."""
    for enc in ("utf-8-sig", "cp1252"):
        try:
            with open(path, encoding=enc, newline="") as fh:
                return list(csv.DictReader(fh))
        except UnicodeDecodeError:
            continue
    raise SystemExit(f"cannot read {path}: save it as CSV UTF-8")


def norm(label):
    """'Not Undoable ', 'not-undoable' -> 'not_undoable'. Anything else is returned as typed."""
    return re.sub(r"[\s\-]+", "_", (label or "").strip().lower())


def has_quota(notes):
    return re.search(r"\bquota\b", notes or "", re.IGNORECASE) is not None


def is_multi_action(tool, *notes):
    """Rubric R10: a tool that bundles several actions. Either labeler wrote multi-action, the name
    starts with manage_, or the description lists its actions ("Actions: a|b|c", "Actions (...): - a ...")."""
    if any(re.search(r"multi[\s\-]?action", n or "", re.IGNORECASE) for n in notes):
        return True
    return bool(re.match(r"manage[_.]", tool.name.split(".")[-1], re.IGNORECASE)
                or re.search(r"\bactions?\s*[:(]", tool.description, re.IGNORECASE))


def read_jsonl(path):
    with open(path, encoding="utf-8") as fh:
        return [ToolRecord.model_validate_json(line) for line in fh]


def find_sheet(returned, key, person):
    if key == "pilot":
        hits = [p for p in glob.glob(os.path.join(returned, "*.csv"))
                if re.search("pilot", p, re.IGNORECASE) and re.search(person, p, re.IGNORECASE)]
    else:
        block = key[-1]
        hits = glob.glob(os.path.join(returned, f"new150_{person}_*block{block}_*.csv"))
    return hits


def load_labels(returned, data, key, person):
    """Return ({tool_id: (class, notes)}, problem or None) for one person in one comparison."""
    if key == "pilot" and person == "yehuda":  # Yehuda's pilot labels are already in pilot50.jsonl
        recs = read_jsonl(os.path.join(data, "pilot50.jsonl"))
        return {r.tool_id: (r.annotator_a or "", "") for r in recs}, None
    hits = find_sheet(returned, key, person)
    if len(hits) != 1:
        return None, f"{'no' if not hits else len(hits)} returned sheet(s) for {person} in {returned}"
    rows = read_csv(hits[0])
    return {r["tool_id"]: (norm(r.get("reversibility_class")), r.get("notes") or "") for r in rows}, None


def expected_tools(data, key):
    if key == "pilot":
        return read_jsonl(os.path.join(data, "pilot50.jsonl"))
    design = {r["tool_id"]: r["block"] for r in read_csv(os.path.join(data, "new150_design.csv"))}
    tools = read_jsonl(os.path.join(data, "new150.jsonl"))
    return [t for t in tools if design[t.tool_id] == key[-1]]


def kappa(pairs):
    n = len(pairs)
    agree = sum(x == y for x, y in pairs)
    ra, rb = Counter(x for x, _ in pairs), Counter(y for _, y in pairs)
    p_o = agree / n
    p_e = sum((ra[c] / n) * (rb[c] / n) for c in CLASSES)
    k = (p_o - p_e) / (1 - p_e) if p_e < 1 else float("nan")
    return {"n": n, "agree": agree, "p_o": p_o, "p_e": p_e, "kappa": k, "a": ra, "b": rb, "cm": Counter(pairs)}


def report(title, who_a, who_b, s, line):
    w = max(len(c) for c in CLASSES)
    out = [f"### {title}", "",
           f"- n = {s['n']} tools; raw agreement = {s['agree']}/{s['n']} = {s['p_o']:.3f}",
           "- chance agreement p_e = sum over classes of (a share)(b share) = "
           + " + ".join(f"({s['a'][c]}/{s['n']})({s['b'][c]}/{s['n']})" for c in CLASSES) + f" = {s['p_e']:.3f}",
           f"- Cohen's kappa = (p_o - p_e) / (1 - p_e) = ({s['p_o']:.3f} - {s['p_e']:.3f}) / (1 - {s['p_e']:.3f}) = **{s['kappa']:.3f}**",
           "", f"Confusion matrix (rows = {who_a}, columns = {who_b}):", "", "```",
           " " * (w + 2) + "  ".join(f"{c:>{w}}" for c in CLASSES)]
    out += [f"{r:>{w}}  " + "  ".join(f"{s['cm'][(r, c)]:>{w}}" for c in CLASSES) for r in CLASSES]
    out += ["```", ""]
    if s["kappa"] < line and line == PILOT_LINE:
        out += [(f"kappa is below the week-1 pilot line of {line}: raise it with the team (week 1's rule was to "
                 "revise the rubric and re-pilot 25 tools)."), ""]
    elif s["kappa"] < line:
        out += [f"kappa is below {line}: report it as the audit table's limitation. Do not re-label.", ""]
    return out


def compare(a):
    os.makedirs(a.out, exist_ok=True)
    md = ["# Agreement report (B3)", "", "Generated by scripts/compare_labels.py. Kappa counts the three classes only.", ""]
    pooled = []
    for key, pa, pb in COMPARISONS:
        tools = expected_tools(a.data, key)
        ids = [t.tool_id for t in tools]
        la, why_a = load_labels(a.returned, a.data, key, pa)
        lb, why_b = load_labels(a.returned, a.data, key, pb)
        print(f"\n== {key}: {pa} vs {pb} ({len(ids)} tools)")
        if why_a or why_b:
            print(f"   skipped: {why_a or why_b}")
            continue
        problems = []
        for who, labels in ((pa, la), (pb, lb)):
            missing = [i for i in ids if i not in labels]
            extra = [i for i in labels if i not in ids]
            blank = [i for i in ids if i in labels and not labels[i][0]]
            bad = {i: labels[i][0] for i in ids if i in labels and labels[i][0] and labels[i][0] not in CLASSES}
            if missing or extra:
                problems.append(f"{who}'s sheet does not list the block's tools ({len(missing)} missing, {len(extra)} extra)")
            if blank:
                problems.append(f"{who} has {len(blank)} unlabeled tool(s)")
            for i, v in bad.items():
                problems.append(f"{who} wrote {v!r} for {i} (must be one of {CLASSES})")
        if problems:
            print("   not complete yet:\n   - " + "\n   - ".join(problems))
            continue

        pairs = [(la[i][0], lb[i][0]) for i in ids]
        s = kappa(pairs)
        line = PILOT_LINE if key == "pilot" else KAPPA_LINE
        text = report(f"{key}: {pa} (annotator_a) vs {pb} (annotator_b)", pa, pb, s, line)
        print("\n".join("   " + x for x in text if not x.startswith("###")))
        md += text
        if key != "pilot":
            pooled += pairs

        by_id = {t.tool_id: t for t in tools}
        settle = []
        for i in ids:
            (ca, na), (cb, nb) = la[i], lb[i]
            qa, qb = has_quota(na), has_quota(nb)
            why = []
            if ca != cb:
                why.append("classes differ")
            elif ca == "not_undoable" and qa != qb:
                why.append("only one wrote quota")
            # The pilot was labeled before R10 (2026-10-13): re-check every multi-action tool, even agreed ones.
            if key == "pilot" and is_multi_action(by_id[i], na, nb):
                why.append("R10 re-check: multi-action, label by its least reversible action")
            if why:
                settle.append((i, ca, cb, na, nb, "; ".join(why)))
        path = os.path.join(a.out, f"adjudication_{key}.csv")
        with open(path, "w", newline="", encoding="utf-8-sig") as fh:
            w = csv.writer(fh)
            w.writerow(["tool_id", "server_id", "name", f"class_{pa}", f"class_{pb}", f"notes_{pa}", f"notes_{pb}",
                        "why_listed", "adjudicated", "quota_final", "rule_needed", "resolution", "description"])
            for i, ca, cb, na, nb, why in settle:
                t = by_id[i]
                w.writerow([i, t.server_id, t.name, ca, cb, na, nb, why, "", "", "", "", t.description])
        n_class = sum(ca != cb for _, ca, cb, *_ in settle)
        n_r10 = sum("R10" in why for *_, why in settle)
        summary = (f"to settle: {len(settle)} ({n_class} class disagreements"
                   + (f", {n_r10} multi-action tools re-checked under R10" if n_r10 else "") + ")")
        print(f"   {summary} -> {path}")
        md += [summary[0].upper() + summary[1:] + ".", ""]

    if len(pooled) == 150:
        s = kappa(pooled)
        text = report("pooled: the 150 new tools (blocks A, B, C)", "annotator_a", "annotator_b", s, KAPPA_LINE)
        print("\n" + "\n".join(text))
        md += text
    else:
        print(f"\npooled kappa waits for all three blocks ({len(pooled)} of 150 tools compared so far)")
    with open(os.path.join(a.out, "agreement_report.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(md) + "\n")
    print(f"wrote {os.path.join(a.out, 'agreement_report.md')}")


def merge(a):
    final_quota = {}
    for key, pa, pb in COMPARISONS:
        adj_path = os.path.join(a.out, f"adjudication_{key}.csv")
        la, why_a = load_labels(a.returned, a.data, key, pa)
        lb, why_b = load_labels(a.returned, a.data, key, pb)
        if why_a or why_b or not os.path.exists(adj_path):
            print(f"{key}: not ready (run the comparison first)")
            continue
        adj = {r["tool_id"]: r for r in read_csv(adj_path)}
        unsettled = [i for i, r in adj.items() if norm(r["adjudicated"]) not in CLASSES]
        if unsettled:
            print(f"{key}: {len(unsettled)} tool(s) still need `adjudicated` filled in {adj_path}")
            continue
        file = "pilot50.jsonl" if key == "pilot" else "new150.jsonl"
        path = os.path.join(a.data, file)
        recs = read_jsonl(path)
        done = 0
        for r in recs:
            if r.tool_id not in la or r.tool_id not in lb:
                continue
            (ca, na), (cb, _) = la[r.tool_id], lb[r.tool_id]
            if r.tool_id in adj:
                final = norm(adj[r.tool_id]["adjudicated"])
                q = has_quota(adj[r.tool_id]["quota_final"]) or adj[r.tool_id]["quota_final"].strip().lower() in ("yes", "y", "true")
            else:
                final, q = ca, has_quota(na)
            r.annotator_a, r.annotator_b, r.adjudicated, r.reversibility_class = ca, cb, final, final
            ToolRecord.model_validate(r.model_dump())
            if final == "not_undoable":
                final_quota[r.tool_id] = q
            done += 1
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.writelines(r.model_dump_json() + "\n" for r in recs)
        print(f"{key}: wrote labels for {done} tools into {file} ({len(adj)} settled by adjudication)")

    # Quota flags of every adjudicated not-undoable tool, kept beside I1 (ToolRecord has no field for it).
    qpath = os.path.join(a.data, "quota_flags.csv")
    old = {r["tool_id"]: r["quota"] for r in read_csv(qpath)} if os.path.exists(qpath) else {}
    old.update({i: str(q).lower() for i, q in final_quota.items()})
    with open(qpath, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["tool_id", "quota"])
        w.writerows(sorted(old.items()))

    # B5: adjudicated not_undoable tools whose class does not rest on the quota flag alone.
    quota = {i: v == "true" for i, v in old.items()}
    rows = []
    for file in ("pilot50.jsonl", "new150.jsonl"):
        for r in read_jsonl(os.path.join(a.data, file)):
            if r.adjudicated == "not_undoable" and not quota.get(r.tool_id, False):
                rows.append(r)
    servers = Counter(r.server_id for r in rows)
    out = os.path.join(a.data, "not_undoable_for_trackC.jsonl")
    with open(out, "w", encoding="utf-8", newline="\n") as fh:
        fh.writelines(r.model_dump_json() + "\n" for r in rows)
    n_quota = sum(quota.values())
    print(f"\nB5: {len(rows)} not-undoable tools across {len(servers)} servers "
          f"({n_quota} more are not_undoable only through the quota flag and are left out)")
    short_t, short_s = max(0, MIN_TOOLS - len(rows)), max(0, MIN_SERVERS - len(servers))
    print(f"thresholds >= {MIN_TOOLS} tools and >= {MIN_SERVERS} servers: "
          + ("MET" if not (short_t or short_s) else f"SHORT by {short_t} tool(s) and {short_s} server(s)"))
    print(f"wrote {out} and {qpath}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--merge", action="store_true", help="write adjudicated labels back and build the B5 list")
    ap.add_argument("--returned", default="data/registry/raw/sheets_returned")
    ap.add_argument("--out", default="data/registry/raw/adjudication")
    ap.add_argument("--data", default="data/registry")
    a = ap.parse_args()
    merge(a) if a.merge else compare(a)


if __name__ == "__main__":
    main()
