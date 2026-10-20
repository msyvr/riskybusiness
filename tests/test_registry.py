from pathlib import Path

from yjyu.schemas import ToolRecord

REGISTRY = Path(__file__).resolve().parent.parent / "data" / "registry"


def load(name):
    with open(REGISTRY / name, encoding="utf-8") as fh:
        return [ToolRecord.model_validate_json(line) for line in fh]


def test_tools_jsonl_matches_b1_counts():
    tools = load("tools.jsonl")
    assert len(tools) == 1497
    assert len({t.tool_id for t in tools}) == 1497
    assert all(t.source == "registry" for t in tools)
    assert sum(t.destructiveHint == "false" for t in tools) == 415


def test_pilot_is_drawn_from_not_readonly_explicit_false():
    tools = {t.tool_id: t for t in load("tools.jsonl")}
    pilot = load("pilot50.jsonl")
    assert len(pilot) == 50 and len({p.tool_id for p in pilot}) == 50
    for p in pilot:
        assert tools[p.tool_id].model_dump(exclude={"annotator_a", "annotator_b", "adjudicated", "reversibility_class"}) \
            == p.model_dump(exclude={"annotator_a", "annotator_b", "adjudicated", "reversibility_class"})
        assert p.destructiveHint == "false" and p.readOnlyHint != "true"
