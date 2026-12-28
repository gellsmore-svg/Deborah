"""Cognitive work that outlasts a session: what a process is, how far one piece of it has got, and what wakes it.

A process is an ordinary Deborah PLAN, so it can be read, changed and versioned like any other. Its fields already say what
is needed: ``INTENT`` what it is for, ``ASSUMES`` what has to be there first, ``REEVALUATE_WHEN`` what gives rise to it, and
``OUTCOMES`` when it may stop.

An undertaking is one application of a process to one matter. It is plain data that the consumer keeps where it keeps
everything else. Each change gives back a new record and leaves the old one as it was. So what one model worked out in one
session is there for another model in the next, with what it left open and why.

Nothing here thinks, runs by itself, or decides what matters. It makes sure that nothing is called done which is not, that
what was put off can be found again, and that work which gets nowhere is noticed.
"""

from __future__ import annotations

import hashlib
import json
from copy import deepcopy

from deborah.grammar.parser import parse_document
from deborah.grammar.plan_export import document_to_plan

CONTRACT = "deborah.undertaking/1"
STATES = ("under way", "resting", "finished", "given up")
STEP_STATES = ("open", "done", "waiting", "set aside")
CHANGES = ("done", "waiting", "set_aside", "again", "branches", "rest", "finish", "give_up")
BARREN = 2  # sessions in a row that found nothing new, before going on needs a reason
MAX_BRANCHES, MAX_NOTES, MAX_TEXT = 24, 200, 4000


class Unsound(ValueError):
    """The change would say something about the work that is not so."""


def _said(value, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise Unsound(f"{name} has to be said in words.")
    if len(value) > MAX_TEXT:
        raise Unsound(f"{name} may have at most {MAX_TEXT} characters.")
    return value.strip()


def _plain(text: str) -> str:
    return " ".join(text.casefold().replace("_", " ").split()).rstrip(".")


def process(text: str) -> dict:
    """A process as its author wrote it, reduced to what an undertaking needs."""
    plan = document_to_plan(parse_document(text), text)
    if not plan["steps"]:
        raise Unsound("A process needs steps.")
    if not plan.get("reevaluate_when"):
        raise Unsound("Say under REEVALUATE_WHEN what gives rise to this process.")
    if not plan.get("outcomes"):
        raise Unsound("Say under OUTCOMES when it may stop.")
    return {
        "id": plan["plan_id"], "revision": plan["revision"], "sha256": plan["content_sha256"], "purpose": plan["intent"],
        "needs": plan["assumes"], "arises_when": plan["reevaluate_when"], "may_stop_when": plan["outcomes"], "on_uncertainty": plan["on_uncertainty"],
        "steps": [{"id": str(step.get("name") or step["source_step"] or step["id"]), "does": step["action"], "why": step.get("purpose"),
                   "gives": step.get("output"), "kind": step["control"]["kind"], "within": step["containment"]} for step in plan["steps"]],
    }


def concerns(definition: dict, happened: str) -> bool:
    """Whether something of this sort gives rise to a process. The words have to be those that the process names."""
    return _plain(happened) in map(_plain, definition["arises_when"])


def begin(definition: dict, matter: str, *, because: str, by: str, at: str, about: list | None = None, key: str | None = None) -> dict:
    """Take up a process for one matter. ``about`` names the exact things that it concerns."""
    matter, because = _said(matter, "The matter"), _said(because, "The reason")
    name = key or "und-" + hashlib.sha256(json.dumps([definition["id"], matter, about or [], at]).encode()).hexdigest()[:20]
    return {
        "contract": CONTRACT, "id": name, "process": {key: definition[key] for key in ("id", "revision", "sha256")}, "matter": matter, "about": list(about or []),
        "state": "under way", "began": {"because": because, "by": _said(by, "Who began it"), "at": at},
        "steps": {step["id"]: {"state": "open", "notes": []} for step in definition["steps"]}, "branches": {}, "rest": None, "end": None,
        "sessions": [], "adapted": [],
    }


def _ours(record: dict, definition: dict) -> None:
    if record.get("contract") != CONTRACT or record["process"]["id"] != definition["id"]:
        raise Unsound("That is not an undertaking of this process.")
    if record["process"]["sha256"] != definition["sha256"]:
        raise Unsound("The process has changed since. Adapt the undertaking first.")


def _step(record: dict, name) -> dict:
    if name not in record["steps"]:
        raise Unsound(f"There is no step {name!r}. The steps are: {', '.join(record['steps'])}.")
    return record["steps"][name]


def _note(place: dict, text: str, refs, by: str, at: str) -> bool:
    """Keep a finding. Whether it says anything that was not said before."""
    fresh = _plain(text) not in {_plain(note["found"]) for note in place["notes"]}
    if len(place["notes"]) >= MAX_NOTES:
        raise Unsound("There is no more room for notes here. Give up this undertaking or finish it, and begin another.")
    place["notes"].append({"found": text, "refs": list(refs or []), "by": by, "at": at})
    return fresh


def unresolved(record: dict) -> list[str]:
    """What stands between an undertaking and its end."""
    return [f"step {name} is {row['state']}" for name, row in record["steps"].items() if row["state"] in ("open", "waiting")] + [
        f"branch {name} is {row['state']}" for name, row in record["branches"].items() if row["state"] == "open"]


def advance(record: dict, definition: dict, changes: dict, *, by: str, at: str) -> dict:
    """The undertaking after one session's work, or part of one. All of the changes hold, or none.

    ``done``       ``[{step, found, refs}]``      a step was carried out. What was found is said, even if it is nothing
    ``waiting``    ``[{step, needs}]``            it cannot be carried out until something is there
    ``set_aside``  ``[{step, because}]``          it does not bear on this matter
    ``again``      ``[{step, because}]``          it has to be done once more
    ``branches``   ``[{id, what, from}]`` opens a further line of enquiry. With ``found`` it is closed, with ``reopen_when`` it is put off, and with ``because`` alone it is taken up again
    ``rest``       ``{because, until}``           stop for now. ``until`` lists what should wake it
    ``finish``     ``{account, remains}``         it has come to its end. What stays open is said, or ``remains`` says that nothing does
    ``give_up``    ``{because}``                  it is not worth going on with
    """
    _ours(record, definition)
    if not isinstance(changes, dict) or not changes or set(changes) - set(CHANGES):
        raise Unsound("Changes are among: " + ", ".join(CHANGES) + ".")
    if record["state"] in ("finished", "given up"):
        raise Unsound("This undertaking has ended. Begin another, and say what is new.")
    if sum(name in changes for name in ("rest", "finish", "give_up")) > 1:
        raise Unsound("It can rest, finish or be given up, and only one of these.")
    record, by, fresh, did = deepcopy(record), _said(by, "Who did it"), False, []
    if record["state"] == "resting":
        record["state"], record["rest"] = "under way", None
    for row in changes.get("done") or []:
        place = _step(record, row.get("step"))
        fresh |= _note(place, _said(row.get("found"), "What was found"), row.get("refs"), by, at)
        place["state"] = "done"
        did.append(f"did {row['step']}")
    for name, state, reason in (("waiting", "waiting", "needs"), ("set_aside", "set aside", "because"), ("again", "open", "because")):
        for row in changes.get(name) or []:
            place = _step(record, row.get("step"))
            place["state"], place["because"] = state, _said(row.get(reason), f"{reason} for {row['step']}")
            did.append(f"{row['step']}: {state}")
    for row in changes.get("branches") or []:
        fresh |= _branch(record, row, by, at)
        did.append(f"branch {row['id']}")
    session = record["sessions"][-1] if record["sessions"] and record["sessions"][-1]["by"] == by and not record["sessions"][-1]["over"] else None
    if session is None:
        session = {"by": by, "began": at, "did": [], "found_something_new": False, "over": False}
        record["sessions"].append(session)
    session["did"] += did
    session["found_something_new"] |= bool(fresh)
    session["ended"] = at
    for name in ("rest", "finish", "give_up"):
        if name in changes:
            _stop(record, name, changes[name], by, at)
            session["over"] = True
    return record


def _branch(record: dict, row: dict, by: str, at: str) -> bool:
    name = _said(row.get("id"), "A branch's id")
    held = record["branches"].get(name)
    if held is None:
        if len(record["branches"]) >= MAX_BRANCHES:
            raise Unsound(f"At most {MAX_BRANCHES} branches. Put the least consequential into an undertaking of their own.")
        held = record["branches"][name] = {"what": _said(row.get("what"), "What a branch looks into"), "from": row.get("from"), "state": "open", "notes": []}
        if held["from"] is not None and held["from"] not in {*record["steps"], *record["branches"]} - {name}:
            raise Unsound("A branch comes from a step or from another branch.")
        fresh = True
    else:
        fresh = False
    if row.get("found"):
        fresh |= _note(held, _said(row["found"], "What was found"), row.get("refs"), by, at)
        held["state"] = "closed"
    elif row.get("reopen_when"):
        held["state"], held["reopen_when"], held["because"] = "put off", _said(row["reopen_when"], "When to reopen"), _said(row.get("because"), "Why it is put off")
    elif held["state"] != "open":
        held["state"], held["because"] = "open", _said(row.get("because"), "Why a branch is taken up again")
        held.pop("reopen_when", None)
    return fresh


def _stop(record: dict, how: str, said: dict, by: str, at: str) -> None:
    if not isinstance(said, dict):
        raise Unsound(f"{how} is an object with its reasons.")
    if how == "rest":
        until = said.get("until")
        if not isinstance(until, list) or not until or not all(isinstance(item, str) and item.strip() for item in until):
            raise Unsound("Say in until what should wake it, or it would never be found again.")
        record["state"], record["rest"] = "resting", {"because": _said(said.get("because"), "Why it rests"), "until": until, "by": by, "at": at}
    elif how == "finish":
        if left := unresolved(record):
            raise Unsound("It is not finished: " + "; ".join(left) + ". Do these, set them aside with a reason, or let it rest.")
        put_off = [name for name, row in record["branches"].items() if row["state"] == "put off"]
        remains = _said(said.get("remains"), "What remains open, or that nothing does,")
        record["state"], record["end"] = "finished", {"account": _said(said.get("account"), "The account"), "remains": remains, "put_off": put_off, "by": by, "at": at}
    else:
        record["state"], record["end"] = "given up", {"because": _said(said.get("because"), "Why it is given up"), "left": unresolved(record), "by": by, "at": at}


def outlook(record: dict, definition: dict) -> dict:
    """Where it stands, for whoever takes it up next. It needs no memory of the sessions before."""
    _ours(record, definition)
    barren = 0
    for session in reversed(record["sessions"]):
        if session["found_something_new"]:
            break
        barren += 1
    steps = {step["id"]: step for step in definition["steps"]}
    put_off = [{"id": name, "what": row["what"], "reopen_when": row["reopen_when"]} for name, row in record["branches"].items() if row["state"] == "put off"]
    found = {
        "id": record["id"], "process": definition["id"], "purpose": definition["purpose"], "matter": record["matter"], "about": record["about"], "state": record["state"],
        "found": [{"in": name, **note} for part in ("steps", "branches") for name, row in record[part].items() for note in row["notes"]],
        "next": [{"step": name, "does": steps[name]["does"], "why": steps[name]["why"], "gives": steps[name]["gives"]} for name, row in record["steps"].items() if row["state"] == "open"],
        "waiting": [{"step": name, "needs": row["because"]} for name, row in record["steps"].items() if row["state"] == "waiting"],
        "open_branches": [{"id": name, "what": row["what"]} for name, row in record["branches"].items() if row["state"] == "open"], "put_off": put_off,
        "may_stop_when": definition["may_stop_when"], "worked_on_by": list(dict.fromkeys(session["by"] for session in record["sessions"])),
    }
    if record["rest"]:
        found["resting"] = record["rest"]
    if barren >= BARREN and record["state"] == "under way":
        found["getting_nowhere"] = f"The last {barren} sessions found nothing new. Let it rest until something changes, or say what will be done differently."
    if record["end"]:
        found["end"] = record["end"]
    return found


def wakes(record: dict, happened: list[str]) -> list[str]:
    """Which of these happenings a resting undertaking waits for. Each is a sort of event, or the name of a thing that changed."""
    if record["state"] != "resting":
        return []
    wanted = {_plain(item) for item in record["rest"]["until"]}
    return [item for item in happened if _plain(item) in wanted]


def adapt(record: dict, before: dict, after: dict, *, because: str, by: str, at: str) -> dict:
    """The same undertaking under a revised process. What was found stays, a new step is open, and a dropped one is kept as history."""
    _ours(record, before)
    if after["id"] != before["id"]:
        raise Unsound("Another process is another undertaking.")
    if after["sha256"] == before["sha256"]:
        return record
    record, names = deepcopy(record), {step["id"] for step in after["steps"]}
    worded = {step["id"]: step["does"] for step in before["steps"]}
    dropped = {name: row for name, row in record["steps"].items() if name not in names}
    changed = [step["id"] for step in after["steps"] if step["id"] in worded and worded[step["id"]] != step["does"]]
    record["steps"] = {step["id"]: record["steps"].get(step["id"], {"state": "open", "notes": []}) for step in after["steps"]}
    for name in changed:  # it asks for something else now, so having done it before is not enough
        if record["steps"][name]["state"] == "done":
            record["steps"][name] |= {"state": "open", "because": "The step was reworded."}
    record["process"] = {key: after[key] for key in ("id", "revision", "sha256")}
    record["adapted"].append({"because": _said(because, "Why the process changed"), "by": by, "at": at, "from": before["sha256"], "to": after["sha256"],
                              "dropped": dropped, "reworded": changed, "added": sorted(names - set(worded))})
    return record
