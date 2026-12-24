"""Plan export keeps control structure, and the stub does not perform human work."""

from __future__ import annotations

import hashlib

from deborah import StubHandler, document_to_plan, interpret_plan, parse_document

PROCESS = """\
PROCESS ShapeWork (INPUT: notes; OUTPUT: shape)
  1. <frame> STEP — Frame the question. [CODE]
     1.1. <detail> STEP — Name the detail.
  2. <choose> DECISION — Which shape? [HUMAN, GATED]
     2.1. <round> STEP — Use the round shape.
     2.2. <flat> STEP — Use the flat shape.
  3. <repeat> ITERATE — Until the shape holds. [CODE]
     3.1. <check> STEP — Check the shape.
  4. <together> PARALLEL — Two readings. [LLM]
     4.1. <left> STEP — Read left.
     4.2. <right> STEP — Read right.
  5. <hold> AWAIT [EVENT: note; TIMEOUT: never] Wait for a note. [HUMAN, GATED]
"""


def _plan() -> dict:
    text = PROCESS
    return document_to_plan(parse_document(text), source_text=text)


def test_export_preserves_control_and_does_not_invent_dependencies() -> None:
    plan = _plan()
    by_name = {step["name"]: step for step in plan["steps"]}
    detail = by_name["detail"]
    frame = by_name["frame"]
    assert detail["containment"] == frame["id"]
    assert detail["depends_on"] == [frame["id"]]
    assert detail["dependency_basis"] == "containment"
    assert detail["control"]["kind"] == "step"
    assert isinstance(detail["control"]["modifiers"], dict)
    assert detail["reading_order"] == 0
    assert detail["source_step"]
    assert detail["step_ref"].startswith(plan["definition_ref"] + "#")

    choose = by_name["choose"]
    assert choose["control"]["kind"] == "conditional"
    assert choose["control"]["resolved"] is True
    for name in ("round", "flat"):
        child = by_name[name]
        assert child["containment"] == choose["id"]
        assert child["depends_on"] == []
        assert "dependency_basis" not in child
    assert by_name["round"]["reading_order"] == 0
    assert by_name["flat"]["reading_order"] == 1

    repeat = by_name["repeat"]
    assert repeat["control"]["kind"] == "iterative"
    assert by_name["check"]["depends_on"] == []
    assert by_name["check"]["containment"] == repeat["id"]

    together = by_name["together"]
    assert together["control"]["kind"] == "parallel"
    assert by_name["left"]["depends_on"] == []
    assert by_name["right"]["depends_on"] == []

    hold = by_name["hold"]
    assert hold["control"]["kind"] == "unresolved"
    assert hold["control"]["resolved"] is False
    assert hold["depends_on"] == []

    # Sibling reading order is not a dependency.
    assert frame["depends_on"] == []
    assert choose["depends_on"] == []
    assert plan["content_sha256"] == hashlib.sha256(PROCESS.encode("utf-8")).hexdigest()
    assert plan["definition_ref"] == f"{plan['plan_id']}@r{plan['revision']}"


def test_stub_does_not_perform_human_work_or_realise_an_outcome() -> None:
    plan = _plan()
    run = interpret_plan(plan, handler=StubHandler(), validate_profile=None)
    exported = {step["name"]: step for step in plan["steps"]}
    by_id = {step.id: step for step in run.steps}
    # The decision is not given a verdict. The walk stops there, so later steps
    # are asked directly: the stub still must not perform them.
    decision = by_id[exported["choose"]["id"]]
    assert decision.status == "awaiting_decision"
    assert decision.performed_by_human is False
    held = StubHandler()(exported["hold"], {"allow_list": None, "artifacts": {}})
    assert held["status"] == "skipped"
    assert "does not perform human work" in held["reason"]
    assert held["establishes_outcome"] is False
    assert held["performed_by_human"] is False
    for step in run.steps:
        assert step.establishes_outcome is False
        assert step.performed_by_human is False
