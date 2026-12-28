"""Cognitive work is carried over sessions and models, and is not called finished while it is not."""

import json

import pytest

from deborah.grammar.parser import parse_document
from deborah.runtime.cognition import CONTRACT, Unsound, adapt, advance, begin, concerns, outlook, process, unresolved, wakes

TEXT = """
PLAN weigh_a_claim REVISION 1 [STATUS: active]
  REQUEST: Weigh a claim that does not fit.
  TRIGGER: initial_request
  INTENT: The claim is understood well enough to say what it changes.
  ASSUMES: consult
  OUTCOMES:
    - What bears on it has been looked at from each side.
  REEVALUATE_WHEN:
    - dissonance found
    - a premise changed

  PROCESS WeighAClaim (INPUT: claim; OUTPUT: account)
    1. Gather what was understood before.
       PURPOSE: nothing settled is argued again without cause.
       OUTPUT: earlier accounts
    2. Set out what each side takes for granted.
    3. Say how it comes out.
"""
A, B = "model-a", "model-b"


@pytest.fixture
def weigh():
    return process(TEXT)


@pytest.fixture
def work(weigh):
    return begin(weigh, "Whether the bell rang", because="Two reports disagree.", by=A, at="t0", about=["memory:u-1@1"])


def test_a_process_is_read_from_an_ordinary_plan(weigh):
    assert parse_document(TEXT).plans and weigh["purpose"].startswith("The claim is understood") and weigh["needs"] == ["consult"]
    assert [step["id"] for step in weigh["steps"]] == ["1", "2", "3"] and weigh["steps"][0]["gives"] == "earlier accounts"
    assert concerns(weigh, "Dissonance found") and not concerns(weigh, "a new word")
    for lacking in ("  REEVALUATE_WHEN:\n    - dissonance found\n    - a premise changed\n", "  OUTCOMES:\n    - What bears on it has been looked at from each side.\n"):
        with pytest.raises(Unsound):
            process(TEXT.replace(lacking, ""))


def test_another_model_goes_on_where_the_first_stopped(weigh, work):
    first = advance(work, weigh, {"done": [{"step": "1", "found": "It was taken as settled in May.", "refs": ["memory:u-0@2"]}],
                                  "branches": [{"id": "wind", "what": "Whether wind can ring it", "from": "1"}],
                                  "rest": {"because": "The session is ending.", "until": ["next session"]}}, by=A, at="t1")
    assert work["steps"]["1"]["state"] == "open"  # the earlier record is as it was
    kept = json.loads(json.dumps(first))
    seen = outlook(kept, weigh)
    assert seen["found"][0]["found"] == "It was taken as settled in May." and [row["step"] for row in seen["next"]] == ["2", "3"]
    assert seen["open_branches"][0]["id"] == "wind" and seen["resting"]["because"] == "The session is ending."
    second = advance(kept, weigh, {"done": [{"step": "2", "found": "Both assume that bells ring only when pulled."}, {"step": "3", "found": "They heard two bells."}],
                                   "branches": [{"id": "wind", "found": "It can, in a gale."}], "finish": {"account": "Both reports stand.", "remains": "Nothing."}}, by=B, at="t2")
    assert second["state"] == "finished" and outlook(second, weigh)["worked_on_by"] == [A, B] and second["contract"] == CONTRACT


def test_it_cannot_be_called_finished_while_something_is_open(weigh, work):
    with pytest.raises(Unsound, match="step 1 is open"):
        advance(work, weigh, {"finish": {"account": "Done.", "remains": "Nothing."}}, by=A, at="t1")
    now = advance(work, weigh, {"set_aside": [{"step": "1", "because": "There was nothing before."}], "waiting": [{"step": "2", "needs": "the second report"}],
                                "done": [{"step": "3", "found": "Unclear."}], "branches": [{"id": "x", "what": "Another line"}]}, by=A, at="t1")
    assert unresolved(now) == ["step 2 is waiting", "branch x is open"]
    now = advance(now, weigh, {"done": [{"step": "2", "found": "It came."}], "branches": [{"id": "x", "reopen_when": "The bell is found.", "because": "It cannot be looked into yet."}]}, by=A, at="t2")
    with pytest.raises(Unsound, match="remains"):
        advance(now, weigh, {"finish": {"account": "Done."}}, by=A, at="t3")
    done = advance(now, weigh, {"finish": {"account": "Done.", "remains": "The other line."}}, by=A, at="t3")
    assert done["end"]["put_off"] == ["x"]
    with pytest.raises(Unsound, match="ended"):
        advance(done, weigh, {"done": [{"step": "1", "found": "More."}]}, by=A, at="t4")


def test_repeating_oneself_is_not_progress(weigh, work):
    for session, at in enumerate(("t1", "t2", "t3")):
        work = advance(work, weigh, {"done": [{"step": "1", "found": "Nothing was known. " if session else "nothing was  known"}], "again": [{"step": "1", "because": "To be sure."}],
                                     "rest": {"because": "Enough.", "until": ["next session"]}}, by=A, at=at)
    work = advance(work, weigh, {"again": [{"step": "1", "because": "Once more."}]}, by=B, at="t4")
    assert "found nothing new" in outlook(work, weigh)["getting_nowhere"]
    work = advance(work, weigh, {"done": [{"step": "1", "found": "A letter from May turned up."}]}, by=B, at="t5")
    assert "getting_nowhere" not in outlook(work, weigh)


def test_what_rests_says_what_wakes_it(weigh, work):
    with pytest.raises(Unsound, match="never be found again"):
        advance(work, weigh, {"rest": {"because": "Tired."}}, by=A, at="t1")
    resting = advance(work, weigh, {"rest": {"because": "It needs the letter.", "until": ["memory:u-9", "A premise changed"]}}, by=A, at="t1")
    assert wakes(resting, ["memory:u-1", "a premise changed"]) == ["a premise changed"] and wakes(work, ["a premise changed"]) == []
    assert advance(resting, weigh, {"done": [{"step": "1", "found": "x"}]}, by=B, at="t2")["state"] == "under way"


def test_a_process_can_be_changed_while_it_is_being_applied(weigh, work):
    now = advance(work, weigh, {"done": [{"step": "1", "found": "First."}, {"step": "2", "found": "Second."}]}, by=A, at="t1")
    newer = process(TEXT.replace("REVISION 1", "REVISION 2").replace("Set out what each side takes for granted.", "Set out what every side, the objection too, takes for granted.")
                    .replace("    3. Say how it comes out.", "    3. Say how it comes out.\n    4. Look for what would overturn it."))
    with pytest.raises(Unsound, match="Adapt"):
        advance(now, newer, {"done": [{"step": "4", "found": "x"}]}, by=B, at="t2")
    adapted = adapt(now, weigh, newer, because="The objection was let off.", by=B, at="t2")
    assert {name: row["state"] for name, row in adapted["steps"].items()} == {"1": "done", "2": "open", "3": "open", "4": "open"}
    assert adapted["steps"]["2"]["notes"][0]["found"] == "Second." and adapted["adapted"][0]["added"] == ["4"]
    shorter = process(TEXT.replace("    2. Set out what each side takes for granted.\n", ""))
    assert adapt(now, weigh, shorter, because="Too long.", by=A, at="t3")["adapted"][0]["dropped"]["2"]["notes"]


def test_unclear_changes_are_refused_whole(weigh, work):
    for wrong in ({}, {"else": 1}, {"done": [{"step": "9", "found": "x"}]}, {"done": [{"step": "1"}]}, {"set_aside": [{"step": "1"}]},
                  {"branches": [{"id": "b"}]}, {"branches": [{"id": "b", "what": "w", "from": "nowhere"}]},
                  {"rest": {"because": "a", "until": ["b"]}, "give_up": {"because": "c"}}):
        with pytest.raises(Unsound):
            advance(work, weigh, wrong, by=A, at="t1")
    assert advance(work, weigh, {"give_up": {"because": "It does not matter any more."}}, by=A, at="t1")["end"]["left"]
