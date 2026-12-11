"""One optional, explicitly invoked inquiry on a Tirzah work item."""

from copy import deepcopy
from dataclasses import dataclass


CONTRACT = "deborah.bounded-inquiry/1"
DISPOSITIONS = ("learned", "no-change", "non-progress", "deferred")


@dataclass(frozen=True)
class Inquiry:
    purpose: str
    question: str
    context: str
    alternatives: tuple[str, ...]
    grounds: tuple
    max_attempts: int

    def payload(self) -> dict:
        strings = (self.purpose, self.question, self.context, *self.alternatives)
        if not all(isinstance(item, str) and item.strip() for item in strings):
            raise ValueError("Inquiry purpose, question, context and alternatives must be explicit")
        if len(set(self.alternatives)) != len(self.alternatives) or len(self.alternatives) < 2:
            raise ValueError("A discriminating inquiry needs distinct alternatives")
        if not self.grounds or len(set(self.grounds)) != len(self.grounds):
            raise ValueError("Supply distinct exact ground references")
        if type(self.max_attempts) is not int or self.max_attempts < 1:
            raise ValueError("Inquiry capacity must be explicit and positive")
        return {"contract": CONTRACT, "purpose": self.purpose, "question": self.question,
                "context": self.context, "alternatives": list(self.alternatives),
                "grounds": [ref.data() for ref in self.grounds], "max_attempts": self.max_attempts}


def run_once(engine, principal, scope, work, *, authorize, investigate) -> dict:
    """Execute at most one authorised attempt and record the result with source CAS.

    The host supplies both its current authority decision and the investigator. The
    latter receives only the exact approved request and visible ground snapshots.
    An interruption leaves a durable claim for explicit release by its holder or
    administrator. The host owns external dispatch and any later reopening decision.
    """
    from tirzah.experimental.consumer import Conflict, Denied, Ref, Unavailable

    try:
        record = engine.read(principal, work)
        if work.kind != "work" or record["scope"] != scope:
            return {"status": "unavailable"}
        payload = record["payload"]
        grounds = tuple(Ref(*ref) for ref in payload["grounds"])
        request = Inquiry(payload["purpose"], payload["question"], payload["context"],
                          tuple(payload["alternatives"]), grounds, payload["max_attempts"])
        if payload != request.payload():
            return {"status": "invalid-request"}
        if engine.latest(principal, scope, "work", work.key) != work:
            return {"status": "conflict"}
        if record["status"] != "pending":
            return {"status": "conflict"}
        if record["attempt"] >= request.max_attempts:
            return {"status": "budget-exhausted"}
        if authorize(principal, scope, work, request) is not True:
            return {"status": "unavailable"}
        if investigate is None:
            return {"status": "provider-unavailable"}
        with engine.edit(principal, engine.revision(principal, scope)) as update:
            update.require_current(*grounds)
            sources = [update.closure(ref)[ref] for ref in grounds]
            claim = update.claim(work)
    except (Denied, Unavailable):
        return {"status": "unavailable"}
    except Conflict:
        return {"status": "conflict"}
    except (KeyError, TypeError, ValueError):
        return {"status": "invalid-request"}

    try:
        if authorize(principal, scope, work, request) is not True:
            return {"status": "unavailable"}
        with engine.edit(principal, engine.revision(principal, scope)) as update:
            update.require_current(claim, *grounds)
        result = investigate(deepcopy(payload), deepcopy(sources))
        if not _valid_result(result):
            return {"status": "invalid-result", "claim": claim}
        if authorize(principal, scope, work, request) is not True:
            return {"status": "unavailable"}
        with engine.edit(principal, engine.revision(principal, scope)) as update:
            update.require_current(claim, *grounds)
            published = update.complete(claim, result, expect_current=grounds)
        return {"status": "recorded", "work": published}
    except (Denied, Unavailable):
        return {"status": "unavailable"}
    except Conflict:
        return {"status": "conflict"}
    except OSError:
        return {"status": "provider-unavailable", "claim": claim}


def _valid_result(result) -> bool:
    """Require an inspectable disposition, without deriving an epistemic verdict."""
    if not isinstance(result, dict) or set(result) != {"disposition", "reason", "learning", "reopening"}:
        return False
    if result["disposition"] not in DISPOSITIONS or not isinstance(result["reason"], str) or not result["reason"].strip():
        return False
    for field in ("learning", "reopening"):
        if not isinstance(result[field], list) or not all(isinstance(item, str) and item.strip() for item in result[field]):
            return False
    return result["disposition"] != "deferred" or bool(result["reopening"])


def release_interrupted(engine, principal, scope, work, *, reason: str):
    """Release one exact interrupted claim without restoring its investigation budget."""
    from tirzah.experimental.consumer import Conflict, Denied, Unavailable

    try:
        expected = engine.revision(principal, scope)
        record = engine.read(principal, work)
        if (record["scope"] != scope or record["status"] != "claimed"
                or engine.latest(principal, scope, "work", work.key) != work):
            return {"status": "conflict"}
        with engine.edit(principal, expected) as change:
            released = change.release(work, reason)
        return {"status": "released", "work": released, "attempts_consumed": record["attempt"]}
    except (Denied, Unavailable):
        return {"status": "unavailable"}
    except Conflict:
        return {"status": "conflict"}
