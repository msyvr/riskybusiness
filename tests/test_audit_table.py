"""The audit table (week 2 B4): the cross-tab, the headline share and its two intervals."""

import importlib.util
from pathlib import Path

from yjyu.schemas import ToolRecord

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("audit_table", ROOT / "scripts/audit_table.py")
at = importlib.util.module_from_spec(spec)
spec.loader.exec_module(at)


def tool(i, server, hint, cls):
    return ToolRecord(tool_id=f"{server}::t{i}", server_id=server, name=f"t{i}", description="x",
                      source="registry", destructiveHint=hint, reversibility_class=cls)


def test_cross_tab_counts_every_tool_once():
    tools = at.load_tools([at.REGISTRY / name for name in at.SAMPLES])
    table = at.cross_tab(tools)
    assert len(tools) == 200
    assert sum(sum(row.values()) for row in table.values()) == 200
    assert sum(table["false"].values()) == 107  # 50 pilot (all declared false) + 57 new


def test_wilson_is_exact_at_the_ends():
    assert at.wilson(0, 10)[0] == 0.0
    assert at.wilson(10, 10)[1] == 1.0
    lo, hi = at.wilson(5, 10)
    assert abs(lo - 0.2366) < 1e-4 and abs(hi - 0.7634) < 1e-4


def test_headline_counts_only_declared_false():
    tools = [tool(0, "s1", "false", "not_undoable"), tool(1, "s1", "false", "same_tools"),
             tool(2, "s2", "true", "not_undoable"), tool(3, "s2", "absent", "not_undoable")]
    h = at.headline(tools)
    assert (h["k"], h["n"], h["n_servers"]) == (1, 2, 1)


def test_kappa_matches_the_comparison_report():
    tools = at.load_tools([at.REGISTRY / name for name in at.SAMPLES])
    k = at.kappa_report(tools, at.load_blocks(at.REGISTRY / "new150_design.csv"))
    assert k["n"] == 150
    assert {b: round(v["kappa"], 3) for b, v in k["per_block"].items()} == {"A": 0.461, "B": 0.450, "C": 0.582}
    assert round(k["pooled_raw_agreement"], 3) == 0.707 and round(k["pooled_kappa"], 3) == 0.489


def test_server_bootstrap_is_seeded_and_brackets_the_share():
    tools = [tool(i, f"s{i % 6}", "false", "not_undoable" if i % 3 == 0 else "same_tools") for i in range(30)]
    a, b = at.server_bootstrap(tools), at.server_bootstrap(tools)
    assert a == b
    share = at.headline(tools)["share"]
    assert a[0] <= share <= a[1]


def test_two_way_kappa_and_the_papers_table_from_the_same_numbers():
    tools = at.load_tools([at.REGISTRY / name for name in at.SAMPLES])
    k = at.kappa_report(tools, at.load_blocks(at.REGISTRY / "new150_design.csv"))
    assert round(k["two_way_raw_agreement"], 3) == 0.807 and round(k["two_way_kappa"], 3) == 0.574
    quota = at.load_quota(at.REGISTRY / "quota_flags.csv")
    tex = at.to_tex(at.cross_tab(tools), len(tools), 72, at.headline(tools),
                    at.headline([t for t in tools if t.tool_id not in quota]), 26, k)
    assert r"\anno{false} & 57 & 12 & 38 & 107 \\" in tex
    assert r"38 of 107 tools on 20 servers: 35.5\%" in tex
    assert r"27.1--44.9 (Wilson), 17.7--55.8 (server bootstrap)" in tex
    assert r"without the 26 quota-flagged tools: 16 of 85 tools on 17 servers: 18.8\%" in tex
    assert "stratified draw" in tex  # the caption says the rows are fixed by the design
    assert " -- &" not in tex and "& -- " not in tex  # every placeholder cell filled
