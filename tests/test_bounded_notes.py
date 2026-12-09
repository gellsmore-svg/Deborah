"""Exercise a bounded three-step process against a custom local handler."""

from random import Random

import pytest

from deborah import document_to_plan, interpret_plan, parse_document
from deborah.conformance import validate_plan
from deborah.grammar import validate_document
from deborah.render import render_plan


NOTES_PROCESS = """\
PLAN LocalNotes REVISION 1 [STATUS: draft]
  REQUEST: Answer using local notes
  TRIGGER: initial_request
  INTENT: Answer only from available notes
  ON_UNCERTAINTY: record
  ASSUMES: notes.read@1
  OUTCOMES:
    - answer with a cited note, or defer
  PROCESS AnswerFromNotes (INPUT: question; OUTPUT: answer_or_defer)
    1. <read-notes> CALL notes.read — Read the local notes. [CODE, DETERMINISTIC]
       BINDS: requirement-local-notes
    2. <draft-reading> STEP — Draft a provisional reading. [LLM, STOCHASTIC]
       CONSTRAINTS: do not invent a source
    3. <await-evidence> AWAIT [EVENT: supporting note; TIMEOUT: never] Await supporting evidence if needed. [HUMAN, GATED]
"""


class NotesHandler:
    def __init__(self, note):
        self.note = note
        self.dispatched = []
        self.sampler = Random(7)

    def __call__(self, step, context):
        self.dispatched.append(step["name"])
        if step["construct"] == "CALL":
            return {"status": "completed", "result": {"note": self.note}}
        note = context["artifacts"]["s1"]["note"]
        if step["construct"] == "STEP":
            reading = self.sampler.choice(note.splitlines()) if note else None
            return {"status": "completed", "result": {"reading": reading}}
        if step["construct"] == "AWAIT" and context["artifacts"]["s2"]["reading"] is None:
            return {"status": "awaiting_decision", "reason": "No supporting note", "residual": True}
        return {"status": "completed"}


def test_notes_narrative_formal_and_realisation():
    notes = "Delivery receipt A\nVerification log B"
    handler = NotesHandler(notes)
    document = parse_document(NOTES_PROCESS)
    assert validate_document(document) == []
    plan = document_to_plan(document)
    assert validate_plan(plan) == validate_plan(plan) == []
    assert handler.dispatched == []

    steps = plan["steps"]
    assert [step["construct"] for step in steps] == ["CALL", "STEP", "AWAIT"]
    assert steps[0]["binds"] == ["requirement-local-notes"]
    assert ["STOCHASTIC" in step["action"] for step in steps] == [False, True, False]
    narrative = render_plan(NOTES_PROCESS, profile="narrative_steps")
    phrases = ("Read the local notes", "Draft a provisional reading", "Await supporting evidence")
    indices = [narrative.index(phrase) for phrase in phrases]
    assert indices == sorted(indices)
    assert all(phrase in step["action"] for phrase, step in zip(phrases, steps, strict=True))

    options = {"enforce_capability_scope": True, "allow_list": {"notes.read"}}
    completed = interpret_plan(plan, handler=handler, **options)
    assert completed.terminal == "complete"
    assert completed.steps[1].result["reading"] in notes.splitlines()
    assert handler.dispatched == ["read-notes", "draft-reading", "await-evidence"]

    deferred = interpret_plan(plan, handler=NotesHandler(None), **options)
    assert deferred.terminal == "open"
    assert deferred.steps[-1].status == "awaiting_decision"
    assert deferred.steps[-1].reason == "No supporting note"
    assert deferred.unresolved

    exhausted = interpret_plan(plan, handler=NotesHandler("Receipt A"), max_steps=2, **options)
    assert exhausted.terminal == "blocked"
    assert len(exhausted.steps) == 2
    assert {"type": "plan.bound_reached", "max_steps": 2} in exhausted.events


@pytest.mark.parametrize(("assumes", "allow", "reason"), [
    (["notes.list"], {"notes.read"}, "undeclared"),
    (["notes.read"], {"notes.list"}, "outside the effective execution scope"),
    (["notes.read"], set(), "outside the effective execution scope"),
    (["notes.read"], None, "requires an explicit allow_list"),
])
def test_scope_refuses_before_custom_handler_runs(assumes, allow, reason):
    plan = document_to_plan(parse_document(NOTES_PROCESS))
    plan["assumes"] = assumes
    handler = NotesHandler("Receipt A")

    refused = interpret_plan(plan, handler=handler, enforce_capability_scope=True, allow_list=allow)

    assert refused.terminal == "refused"
    assert handler.dispatched == []
    assert reason in (refused.steps[0].reason if refused.steps else refused.unresolved[0])


def test_call_target_cannot_be_hidden_by_allowed_tools_hint():
    plan = document_to_plan(parse_document(NOTES_PROCESS))
    plan["steps"][0]["action"] = "notes.secret — Read a private note"
    assert plan["steps"][0]["allowed_tools"] == ["notes.read"]
    handler = NotesHandler("Receipt A")

    refused = interpret_plan(
        plan, handler=handler, enforce_capability_scope=True, allow_list={"notes.read"},
    )

    assert refused.terminal == "refused"
    assert "notes.secret" in refused.steps[0].reason
    assert handler.dispatched == []


@pytest.mark.parametrize("has_empty_assumes", [True, False])
def test_legacy_missing_scope_still_passes_unrestricted_allow_list(has_empty_assumes):
    plan = document_to_plan(parse_document(NOTES_PROCESS))
    if has_empty_assumes:
        plan["assumes"] = []
    else:
        plan.pop("assumes")
    handler = NotesHandler("Receipt A")

    def dispatch(step, context):
        assert context["allow_list"] is None
        return handler(step, context)

    assert interpret_plan(plan, handler=dispatch).terminal == "complete"
    assert handler.dispatched[0] == "read-notes"
