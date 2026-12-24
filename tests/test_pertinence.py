from deborah.runtime.pertinence import check, plan

OK = {"inquiries": [
    {"id": "b", "decision": "attend", "dimensions": {"discrimination": "separates coating from batch causes"}},
    {"id": "a", "decision": "defer", "dimensions": {"consequentiality": "broad"}, "reopen_when": "B implicates the coating type"},
]}


def test_wellformed_judgement_and_capacity_is_applied_after_pertinence():
    assert check(OK, ["a", "b"]) == []
    two = {"inquiries": [dict(OK["inquiries"][0]), {**OK["inquiries"][0], "id": "c"}]}
    assert plan(two, 1) == [{"id": "b", "plan": "attend"}, {"id": "c", "plan": "deferred-capacity"}]


def test_scores_missing_conditions_and_actions_are_rejected():
    bad = {"inquiries": [
        {"id": "a", "decision": "attend", "dimensions": {"intentionality": "0.8"}},
        {"id": "b", "decision": "defer", "dimensions": {"dissonance": "x"}},
        {"id": "c", "decision": "reopen", "dimensions": {"substantiation": "new data"}},
        {"id": "d", "decision": "attend", "dimensions": {"urgency": "high"}, "action": "disable the job"},
    ]}
    errors = " | ".join(check(bad, ["a", "b", "c", "d", "e"]))
    for expected in ("not scores", "reopening condition", "triggered", "dimensions must be among",
                     "never authorises external action", "no judgement for: e"):
        assert expected in errors


def test_planner_cannot_dispatch_unchecked_external_action_or_malformed_ids():
    import pytest

    bad = {"inquiries": [{"id": "a", "decision": "attend", "dimensions": [], "action": False},
                         {"id": ["malformed"], "decision": "reopen"}]}
    assert check(bad, iter(["a"]))
    with pytest.raises(ValueError, match="validated inquiry judgement"):
        plan(bad, 1)


def test_consumer_selection_preserves_reason_and_condition():
    from deborah.runtime.pertinence import assess

    parked, deferred = assess(OK, ["a", "b"], 0)
    assert parked["decision"] == "attend" and parked["plan"] == "deferred-capacity"
    assert parked["dimensions"] == {"discrimination": "separates coating from batch causes"}
    assert deferred["reopen_when"] == "B implicates the coating type"
