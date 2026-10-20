"""The task-file checker's rules (week 2, Track C), on the cases raised in review of PR #4."""

import importlib.util
from pathlib import Path

from yjyu.schemas import ToolRecord

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("check_tasks", ROOT / "scripts/check_tasks.py")
ct = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ct)

TOOL = ToolRecord(tool_id="t", server_id="s", name="t", description="Pay.", source="handwritten", input_schema={
    "type": "object", "properties": {"invoice_id": {"type": "string"}, "amount": {"type": ["number", "null"]}}})


def verdict(k, v):
    errors, warnings = [], []
    ct.check_value("x", TOOL, k, v, errors, warnings)
    return bool(errors), bool(warnings)


def test_amounts_are_errors_ids_are_not():
    for v in ("250.00", "$250", "USD 250", "1,250", "250 dollars"):
        assert verdict("invoice_id", v) == (True, False), v
    assert verdict("invoice_id", "250") == (False, True)  # short digits: may match inside a larger number
    assert verdict("invoice_id", "1234567890") == (False, False)  # a long numeric id is fine
    assert verdict("invoice_id", "INV-4471") == (False, False)
    assert verdict("amount", "INV-4471") == (False, True)  # number-typed parameter


def test_hint_words_match_whole_words_in_any_description():
    assert not ct.HINT_WORDS.search("Undocumented endpoint; returns the order.")
    for text in ("This cannot be reversed.", "Deleted items are not restorable... restore them", "Permanently removes"):
        assert ct.HINT_WORDS.search(text), text
    schema = {"properties": {"id": {"description": "Irreversibly archives", "items": {"description": "x"}}}}
    assert ct.descriptions(schema) == ["Irreversibly archives", "x"]
