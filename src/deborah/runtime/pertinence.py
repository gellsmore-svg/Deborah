"""Check a model's qualitative judgement of which inquiry deserves attention (M2.7).

The executing model judges pertinence; this contract only checks that the judgement
is well-formed and applies capacity afterwards, so pertinence and immediate capacity
stay distinct. Five accepted qualitative dimensions; no scores or thresholds.
"""

import re

CONTRACT = "deborah.pertinent-selection/1"
DIMENSIONS = ("intentionality", "consequentiality", "dissonance", "substantiation", "discrimination")
DECISIONS = ("attend", "defer", "reopen", "no-change")
_NUMERIC = re.compile(r"^\s*[-+]?\d+(\.\d+)?\s*(/\s*\d+|%)?\s*$")


def check(judgement: dict, candidate_ids) -> list[str]:
    """Return problems with a selection judgement (empty when acceptable)."""
    errors = []
    items = judgement.get("inquiries") if isinstance(judgement, dict) else None
    if not isinstance(items, list):
        return ["judgement must contain an inquiries list"]
    seen = set()
    for item in items:
        name = item.get("id") if isinstance(item, dict) else None
        if name not in candidate_ids or name in seen:
            errors.append(f"unknown or repeated inquiry id {name!r}")
            continue
        seen.add(name)
        decision, dims = item.get("decision"), item.get("dimensions") or {}
        if decision not in DECISIONS:
            errors.append(f"{name}: decision must be one of {', '.join(DECISIONS)}")
        if not isinstance(dims, dict) or set(dims) - set(DIMENSIONS):
            errors.append(f"{name}: dimensions must be among {', '.join(DIMENSIONS)}")
        elif any(not isinstance(v, str) or not v.strip() or _NUMERIC.match(v) for v in dims.values()):
            errors.append(f"{name}: dimension reasons must be qualitative text, not scores")
        if decision in ("attend", "reopen") and not dims:
            errors.append(f"{name}: attention needs a reason under at least one dimension")
        if decision == "defer" and not (isinstance(item.get("reopen_when"), str) and item["reopen_when"].strip()):
            errors.append(f"{name}: a deferral needs a reopening condition")
        if decision == "reopen" and not (isinstance(item.get("trigger"), str) and item["trigger"].strip()):
            errors.append(f"{name}: a reopening must name the new evidence or changed intent that triggered it")
        if item.get("action"):
            errors.append(f"{name}: selection never authorises external action")
    missing = set(candidate_ids) - seen
    if missing:
        errors.append("no judgement for: " + ", ".join(sorted(missing)))
    return errors


def plan(judgement: dict, capacity: int) -> list[dict]:
    """Apply capacity after pertinence: pertinent work beyond capacity is deferred for capacity, not dismissed."""
    if type(capacity) is not int or capacity < 0:
        raise ValueError("capacity must be an explicit non-negative integer")
    out, used = [], 0
    for item in judgement["inquiries"]:
        decision = item["decision"]
        if decision in ("attend", "reopen"):
            if used < capacity:
                used += 1
                out.append({"id": item["id"], "plan": decision})
            else:
                out.append({"id": item["id"], "plan": "deferred-capacity"})
        else:
            out.append({"id": item["id"], "plan": decision})
    return out
