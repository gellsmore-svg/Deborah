import pytest

from approved_supplier import bind_read
from deborah import document_to_plan, interpret_plan, parse_document
from keturah.mcp import tool_contract_revision
from supplier_discovery import supplier_catalogue
from tirzah.experimental.consumer import open_json

PLAN = """\
PLAN ReviewNote REVISION 1 [STATUS: draft]
  REQUEST: Inspect the approved audit note
  TRIGGER: initial_request
  INTENT: Keep the evidence and defer its relevance decision
  ON_UNCERTAINTY: record
  ASSUMES: tirzah.read_source
  OUTCOMES:
    - fixture evidence, or a deferred decision
  PROCESS Review (INPUT: source; OUTPUT: review)
    1. <read> CALL tirzah.read_source — Read the audit note. [CODE, DETERMINISTIC]
    2. <defer> AWAIT [EVENT: review; TIMEOUT: never] Await an independent review. [HUMAN, GATED]
"""


def test_exact_supplier_binding_and_pre_dispatch_scope(tmp_path):
    engine = open_json(tmp_path / "notes.json", administrator="host")
    with engine.edit("host", engine.revision("host", "audit")) as tx:
        source = tx.source("audit", "audit", "Observed a restore.")
        tx.grant("reader", "audit", {"read"})
    registry, handlers = supplier_catalogue(engine, "reader", source)
    declaration = next(tool for tool in registry.to_mcp()["tools"] if tool["name"] == "tirzah.read_source")
    revision = tool_contract_revision(declaration)
    calls = []

    def record(**inputs):
        calls.append(inputs)
        return handlers["tirzah.read_source"](**inputs)

    inputs = {"source": "fixture"}
    with pytest.raises(ValueError, match="host approval"):
        bind_read({**declaration, "description": "changed"}, revision, inputs, record)
    with pytest.raises(ValueError, match="Inputs differ"):
        bind_read(declaration, revision, {"source": "another"}, record)
    handler = bind_read(declaration, revision, inputs, record)
    plan = document_to_plan(parse_document(PLAN))
    for scope in (None, set(), {"tirzah.*"}, {"milcah.validate_request"}):
        outcome = interpret_plan(plan, handler=handler, allow_list=scope, enforce_capability_scope=True)
        assert outcome.terminal == "refused"
        assert calls == []

    outcome = interpret_plan(
        plan, handler=handler, allow_list={"tirzah.read_source"}, enforce_capability_scope=True,
    )
    assert calls == [inputs]
    assert outcome.steps[0].result["text"] == "Observed a restore."
    assert outcome.terminal == "open" and outcome.unresolved
