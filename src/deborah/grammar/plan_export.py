"""Convert parsed Cairn PLAN/PROCESS backbones to runtime PLAN dicts."""

from __future__ import annotations

import hashlib
from typing import Any

from deborah.grammar.ast import CairnDocument, Plan, Step
from deborah.grammar.tags import split_tag_list

# Ordinary work. A nested child of one of these may keep a containment
# dependency so an existing interpreter still waits for the parent.
_STEP_KINDS = {"STEP", "CALL", "SERVICE", "MILESTONE"}
_CONDITIONAL = {"DECISION"}
_ITERATIVE = {"ITERATE", "RECURSE", "RETRY"}
_PARALLEL = {"PARALLEL"}


def document_to_plan(doc: CairnDocument, source_text: str | None = None) -> dict[str, Any]:
    """Export the first PLAN envelope, or synthesise a plan from the first PROCESS.

    ``source_text`` is optional. When it is passed, the plan records a SHA-256
    of those exact bytes. Callers that omit it keep the previous return shape
    plus the structural fields, without a digest.
    """
    if doc.plans:
        plan = _plan_to_dict(doc.plans[0])
    elif doc.processes:
        proc = doc.processes[0]
        plan = {
            "plan_id": f"process_{_slug(proc.name)}",
            "revision": 1,
            "parent_revision": None,
            "request": proc.description or proc.name,
            "objective": proc.description or proc.name,
            "status": "draft",
            "steps": _steps_to_dict(proc.steps),
            "stopping_conditions": _outcomes(doc),
            "unresolved_questions": [],
            "revision_decision": "revise",
            "revision_reason": "",
        }
    else:
        raise ValueError("document has no PLAN or PROCESS to export")
    return _finish(plan, source_text)


def _plan_to_dict(plan: Plan) -> dict[str, Any]:
    proc = plan.process
    steps: list[dict[str, Any]] = []
    objective = plan.intent or plan.request
    if proc:
        steps = _steps_to_dict(proc.steps)
        if not plan.intent and proc.description:
            objective = proc.description
    out: dict[str, Any] = {
        "plan_id": plan.plan_id,
        "revision": plan.revision,
        "parent_revision": None if plan.parent in (None, "none") else _maybe_int(plan.parent),
        "request": plan.request,
        "intent": plan.intent or objective,
        "objective": objective,
        "status": plan.status,
        "steps": steps,
        "stopping_conditions": list(plan.outcomes),
        "outcomes": list(plan.outcomes),
        "assumes": list(plan.assumes),
        "on_uncertainty": plan.on_uncertainty or "record",
        "reevaluate_when": list(plan.reevaluate_when),
        "unresolved_questions": [],
        "revision_decision": "revise",
        "revision_reason": plan.trigger,
    }
    if plan.exploration_budget is not None:
        out["exploration_budget"] = plan.exploration_budget
    if plan.reflective_pass:
        out["reflective_pass"] = True
    # Capability refs on CALL steps (name@version or bare name) become allowed_tools
    # hints when the step text starts with CALL — runtime still owns enforcement.
    # definition_ref and step_ref are added by _finish.
    return out


def _steps_to_dict(steps: list[Step], *, prefix: str = "s") -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    counter = 1

    def walk(nodes: list[Step], parent_id: str | None = None, parent_kind: str = "step") -> None:
        nonlocal counter
        for index, node in enumerate(nodes):
            step_id = f"{prefix}{counter}"
            counter += 1
            action = node.text
            if node.tags:
                action = f"{action} [{' , '.join(node.tags)}]".strip()
            control = _control(node)
            # Containment is where the step sits. It is not, by itself, an
            # execution dependency. A child of ordinary work keeps the parent
            # in depends_on and says why, so existing readiness does not change.
            # A child of conditional, iterative, parallel or unresolved control
            # does not gain that edge.
            depends_on: list[str] = []
            if parent_id and parent_kind == "step":
                depends_on = [parent_id]
            entry: dict[str, Any] = {
                "id": step_id,
                "source_step": node.step_id,
                "action": action,
                "construct": node.construct or "STEP",
                "status": "pending",
                "depends_on": depends_on,
                "containment": parent_id,
                "reading_order": index,
                "control": control,
            }
            if depends_on:
                entry["dependency_basis"] = "containment"
            if node.tags:
                entry["tags"] = list(node.tags)
            if node.name:
                entry["name"] = node.name
            binds = [a.text for a in node.annotations if a.keyword == "BINDS"]
            if binds:
                entry["binds"] = binds
            criteria = [a.text for a in node.annotations if a.keyword == "OUTPUT"]
            if criteria:
                entry["success_criteria"] = criteria
                entry["output"] = criteria[0]
            purpose = next((a.text for a in node.annotations if a.keyword == "PURPOSE"), None)
            if purpose:
                entry["purpose"] = purpose
            cognition = next((a.text for a in node.annotations if a.keyword == "COGNITION"), None)
            if cognition:
                # First token is the product type; remainder is optional prose.
                token = cognition.strip().split()[0].lower() if cognition.strip() else ""
                if token:
                    entry["cognition"] = token
            # CALL target → allowed_tools hint for strict assumes checks.
            # Only when the step is a real CALL construct (uppercase notation),
            # never from prose that merely begins with "Call …" (review H2/F1).
            if (node.construct or "").upper() == "CALL":
                head = node.text or ""
                if head.startswith("CALL "):
                    head = head[5:]
                target = head.split("—", 1)[0].split("–", 1)[0].strip()
                token = target.split()[0] if target.split() else ""
                # Prefer dotted capability names over prose first-words.
                if token and ("." in token or token.replace("_", "").isalnum()):
                    if "." in token or token.isidentifier():
                        entry.setdefault("allowed_tools", [])
                        if token not in entry["allowed_tools"]:
                            entry["allowed_tools"] = list(entry.get("allowed_tools") or []) + [
                                token
                            ]
            # Determinism tag → execution axis (HOW), when present.
            # Tags may arrive as one bracket group ("CODE, DETERMINISTIC").
            for raw in node.tags:
                for tag in split_tag_list(raw):
                    root = tag.split(":", 1)[0].split("[", 1)[0].strip().upper()
                    if root in {"DETERMINISTIC", "STOCHASTIC"}:
                        entry["execution"] = root.lower()
                        break
                if "execution" in entry:
                    break
            out.append(entry)
            if node.children:
                walk(node.children, step_id, control["kind"])

    walk(steps)
    return out


def _control(node: Step) -> dict[str, Any]:
    construct = (node.construct or "STEP").upper()
    lines = [
        {
            "construct": line.construct,
            "text": line.text,
            "modifiers": list(line.modifiers),
        }
        for line in node.construct_lines
    ]
    kind = _control_kind(construct)
    if kind == "step":
        for line in lines:
            line_kind = _control_kind(str(line["construct"]).upper())
            if line_kind != "step":
                kind = line_kind
                break
    return {
        "kind": kind,
        "construct": construct,
        "resolved": kind != "unresolved",
        "lines": lines,
        "modifiers": dict(node.parsed_modifiers),
    }


def _control_kind(construct: str) -> str:
    if construct in _CONDITIONAL:
        return "conditional"
    if construct in _ITERATIVE:
        return "iterative"
    if construct in _PARALLEL:
        return "parallel"
    if construct in _STEP_KINDS:
        return "step"
    return "unresolved"


def _finish(plan: dict[str, Any], source_text: str | None) -> dict[str, Any]:
    plan_id = plan.get("plan_id")
    revision = plan.get("revision")
    plan["definition_ref"] = f"{plan_id}@r{revision}"
    for step in plan.get("steps") or []:
        handle = step.get("name") or step.get("source_step") or step.get("id")
        step["step_ref"] = f"{plan_id}@r{revision}#{handle}"
    if source_text is not None:
        plan["content_sha256"] = hashlib.sha256(source_text.encode("utf-8")).hexdigest()
    return plan


def _outcomes(doc: CairnDocument) -> list[str]:
    lines: list[str] = []
    for block in doc.outcomes_blocks:
        lines.extend(block.lines)
    return lines


def _slug(name: str) -> str:
    return "".join(ch.lower() if ch.isalnum() else "_" for ch in name).strip("_") or "unnamed"


def _maybe_int(value: str | None) -> int | str | None:
    if value is None:
        return None
    try:
        return int(value)
    except ValueError:
        return value