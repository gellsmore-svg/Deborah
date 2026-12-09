"""M1: an optional bounded plan for deferred reconsideration of a meaning change.

A host chooses to run this explicit process for one pending reconsideration.
It is not compulsory for cognition, owns no scheduling, and adopts nothing:
the review verdict is supplied by an independent reviewer, never invented.

Real suppliers at exact pins (set the roots; other revisions are refused):
  DEBORAH_TIRZAH_ROOT   Tirzah 0dddf75  storage, durable work, checkpoints
  DEBORAH_MAHALATH_ROOT Mahalath efdef76 meaning intake and the change being reconsidered
  DEBORAH_KETURAH_ROOT  Keturah faeebb8 discovered declarations and handlers (examples/)

    python examples/reconsideration/bounded_reconsideration.py
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

PINS = {
    "DEBORAH_TIRZAH_ROOT": "0dddf755e022c4eed8d19cd2244ab8deef0d6e58",
    "DEBORAH_MAHALATH_ROOT": "efdef76",
    "DEBORAH_KETURAH_ROOT": "faeebb8",
}
ADMIN, HOST, WORKER = "dh-admin", "dh-host", "dh-worker"
SCOPE = "lexicon"
PLAN = """\
PLAN ReconsiderMeaning REVISION 1 [STATUS: draft]
  REQUEST: Reconsider one recorded change in meaning
  TRIGGER: deferred_work
  INTENT: Decide whether a recorded change alters how dependent work reads the term, adopting nothing automatically
  ON_UNCERTAINTY: record
  ASSUMES: tirzah.page_latest, mahalath.resolve_occurrence
  OUTCOMES:
    - a recorded no-change or review-requested decision, or a deferred decision
  PROCESS Reconsider (INPUT: work; OUTPUT: review)
    1. <pending> CALL tirzah.page_latest — Find the pending reconsideration. [CODE, DETERMINISTIC]
    2. <current> CALL mahalath.resolve_occurrence — Resolve the term as it now reads. [CODE, DETERMINISTIC]
    3. <review> DECISION [ON: whether the change alters dependent reading] Independent review. [HUMAN, GATED]
"""
INPUTS = {
    "tirzah.page_latest": {"kind": "work"},
    "mahalath.resolve_occurrence": {"source_key": "turn-2", "source_revision": 1, "expression": "verified"},
}
VERDICTS = {"accept": "no-change", "reject": "review-requested"}


def setup_paths() -> dict:
    commits = {}
    for variable, pin in PINS.items():
        root = Path(os.environ[variable]).resolve()
        head = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"], capture_output=True, text=True,
                              check=True).stdout.strip()
        if not head.startswith(pin):
            raise SystemExit(f"{variable} is at {head}, expected {pin}")
        commits[variable] = head
        for sub in ("src", "examples"):
            if (root / sub).is_dir() and str(root / sub) not in sys.path:
                sys.path.insert(0, str(root / sub))
    return commits


def seed(path: Path):
    """Host setup: a meaning, a recorded shift and its pending reconsideration (real Mahalath on Tirzah)."""
    from mahalath.tirzah_intake import TirzahLexicon
    from tirzah.experimental.consumer import open_json

    engine = open_json(path, administrator=ADMIN)
    with engine.edit(ADMIN, engine.revision(ADMIN, SCOPE)) as change:
        change.grant(HOST, SCOPE, {"read", "write", "configure", "attest"})
        change.grant(WORKER, SCOPE, {"read", "write"})
    lexicon = TirzahLexicon(engine, HOST, SCOPE)
    lexicon.configure()
    first = lexicon.record_input("turn-1", "The backup was verified after the checksum matched.", speaker="p-a")
    verified = lexicon.admit("verified", "the checksum matched", lexicon.occurrences(first, "verified", "t1"))
    second = lexicon.record_input("turn-2", "Now verified means a clean-machine restore succeeded.", speaker="auditor")
    event = lexicon.shift(verified, "a successful clean-machine restore", lexicon.occurrences(second, "verified", "t2"))
    item = lexicon.request_reconsideration(event)
    return engine, lexicon, item


def bind(declarations: dict, approved: dict, inputs: dict, handlers: dict, calls: list):
    """A trusted host handler for exactly the approved declarations and inputs. Not a sandbox."""
    from deborah.runtime.decide import gated_decision_outcome
    from keturah.mcp import tool_contract_revision
    from tirzah.experimental.consumer import Unavailable

    for name, revision in approved.items():
        if name not in declarations or tool_contract_revision(declarations[name]) != revision:
            raise ValueError(f"The discovered declaration {name} differs from the host approval")
        if name not in inputs:
            raise ValueError(f"No host-approved input for {name}")

    def handle(step, context):
        if step["construct"] == "DECISION":
            return gated_decision_outcome(step, context)
        sid = step.get("id")
        if sid in context["artifacts"]:  # resumed: reuse the durable checkpoint, do not dispatch again
            return {"status": "completed", "result": context["artifacts"][sid]}
        tool = next(iter(step.get("allowed_tools") or []), "")
        if tool not in approved:
            return {"status": "refused", "reason": "not host-approved", "residual": True}
        try:
            calls.append(tool)
            return {"status": "completed", "result": handlers[tool](**inputs[tool])}
        except Unavailable:
            return {"status": "blocked", "reason": "supplier material unavailable"}

    return handle


def run_plan(handler, *, allow_list, max_steps=None, artifacts=None, decisions=None, preflight=False):
    from deborah import document_to_plan, interpret_plan, parse_document

    plan = document_to_plan(parse_document(PLAN))
    return interpret_plan(plan, handler=handler, allow_list=allow_list, enforce_capability_scope=True,
                          max_steps=max_steps, initial_artifacts=artifacts, decisions=decisions,
                          preflight_capability_scope=preflight)


def checkpoint(result) -> dict:
    return {step.id: step.result for step in result.steps if step.status == "completed" and step.result is not None}


def exercise(directory: Path) -> dict:
    import cognitive_suppliers as keturah
    from tirzah.experimental.consumer import Conflict, Ref

    engine, lexicon, item = seed(directory / "memory.json")
    registry, handlers = keturah.catalogue(engine, WORKER, SCOPE, SCOPE)
    declarations = {tool["name"]: tool for tool in registry.to_mcp()["tools"]}
    from keturah.mcp import tool_contract_revision

    approved = {name: tool_contract_revision(declarations[name]) for name in INPUTS}
    report = {"scope_controls": {}}
    allow = set(INPUTS)

    # Missing, empty, wildcard and partial scopes: nothing outside the scope is dispatched.
    for label, scope in (("missing", None), ("empty", set()), ("wildcard", {"tirzah.*", "mahalath.*"}),
                         ("partial", {"tirzah.page_latest"})):
        calls: list = []
        outcome = run_plan(bind(declarations, approved, INPUTS, handlers, calls), allow_list=scope)
        report["scope_controls"][label] = {"terminal": outcome.terminal, "calls": calls}
    calls = []
    static = run_plan(bind(declarations, approved, INPUTS, handlers, calls),
                      allow_list={"tirzah.page_latest"}, preflight=True)
    report["scope_controls"]["static-partial"] = {"terminal": static.terminal, "calls": calls}

    drifted = dict(declarations, **{"tirzah.page_latest": dict(declarations["tirzah.page_latest"], description="changed")})
    try:
        bind(drifted, approved, INPUTS, handlers, [])
        report["drift"] = "accepted"
    except ValueError:
        report["drift"] = "refused at binding"

    # Interrupted: claim the work, run with a capacity of one step, store a durable checkpoint, stop.
    with engine.edit(WORKER, engine.revision(WORKER, SCOPE)) as change:
        claimed = change.claim(item)
    calls = []
    first = run_plan(bind(declarations, approved, INPUTS, handlers, calls), allow_list=allow, max_steps=1)
    plan_key = lexicon.key(f"plan-{item.key}")[:80]
    with engine.edit(WORKER, engine.revision(WORKER, SCOPE)) as change:
        saved = change.source(plan_key, SCOPE, json.dumps(checkpoint(first), sort_keys=True))
    report["interrupted"] = {"terminal": first.terminal, "calls": list(calls), "checkpoint": saved.data()}

    # Resumed in a fresh handler from the durable checkpoint; no verdict yet, so it stays open.
    artifacts = json.loads(engine.read(WORKER, saved)["text"])
    calls = []
    resumed = run_plan(bind(declarations, approved, INPUTS, handlers, calls), allow_list=allow, artifacts=artifacts)
    with engine.edit(WORKER, engine.revision(WORKER, SCOPE)) as change:
        change.source(plan_key, SCOPE, json.dumps(checkpoint(resumed), sort_keys=True), prior=saved)
        released = change.release(claimed, "awaiting independent review")
    report["resumed"] = {"terminal": resumed.terminal, "unresolved": resumed.unresolved, "calls": list(calls),
                         "current_reading": checkpoint(resumed).get("s2"), "work": engine.read(WORKER, released)["status"]}

    # The reviewer's verdict arrives later: the plan completes with no supplier calls and publishes once.
    latest = engine.latest(WORKER, SCOPE, "source", plan_key)
    artifacts = json.loads(engine.read(WORKER, latest)["text"])
    with engine.edit(WORKER, engine.revision(WORKER, SCOPE)) as change:
        claimed = change.claim(released)
    calls = []
    decided = run_plan(bind(declarations, approved, INPUTS, handlers, calls), allow_list=allow, artifacts=artifacts,
                       decisions={"s3": "accept"})
    verdict = checkpoint(decided).get("s3") or {}
    if decided.terminal != "complete" or verdict.get("selected") not in VERDICTS:
        raise RuntimeError(f"No recorded verdict to publish: {decided.terminal} {verdict}")
    trigger = Ref(*engine.read(WORKER, claimed)["trigger"])
    result = {"outcome": VERDICTS[verdict["selected"]], "verdict": verdict["selected"],
              "reviewed_by": "independent-reviewer", "adopted": False}
    with engine.edit(WORKER, engine.revision(WORKER, SCOPE)) as change:
        done = change.complete(claimed, result, expect_current=(trigger,))
    report["decided"] = {"terminal": decided.terminal, "calls": list(calls), "verdict": verdict,
                         "published": engine.read(WORKER, done)["result"]}

    # Duplicate publication of the same verdict writes nothing.
    revision = engine.revision(WORKER, SCOPE)
    try:
        with engine.edit(WORKER, revision) as change:
            change.complete(claimed, result, expect_current=(trigger,))
        report["duplicate_publication"] = "written"
    except Conflict:
        report["duplicate_publication"] = "refused" if engine.revision(WORKER, SCOPE) == revision else "partial"

    # A principal without grants: the supplier's own boundary blocks the plan.
    _, denied_handlers = keturah.catalogue(engine, "dh-stranger", SCOPE, SCOPE)
    calls = []
    denied = run_plan(bind(declarations, approved, INPUTS, denied_handlers, calls), allow_list=allow)
    report["denied_principal"] = {"terminal": denied.terminal, "calls": list(calls)}
    report["meanings_unchanged"] = [lexicon.sense(ref)["sense"] for ref in lexicon.meanings_for("verified")]
    return report


if __name__ == "__main__":
    import tempfile

    commits = setup_paths()
    with tempfile.TemporaryDirectory(prefix="deborah-m1-") as directory:
        print(json.dumps({"pins": commits, **exercise(Path(directory))}, indent=2))
