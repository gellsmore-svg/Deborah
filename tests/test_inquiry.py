import pytest

from deborah.runtime.inquiry import Inquiry, release_interrupted, run_once


tirzah = pytest.importorskip("tirzah.experimental.consumer")
SCOPE, ADMIN, WORKER = "inquiry", "admin", "worker"
RESULT = {"disposition": "deferred", "reason": "The apparatus cannot discriminate the hypotheses.",
          "learning": ["A finite model exhibits the effect under a declared boundary."],
          "reopening": ["A calibrated observation distinguishes the physical hypotheses."]}


@pytest.fixture
def pending(tmp_path):
    path = tmp_path / "mind.json"
    engine = tirzah.open_json(path, administrator=ADMIN)
    with engine.edit(ADMIN, engine.revision(ADMIN, SCOPE)) as change:
        change.grant(WORKER, SCOPE, {"read", "write"})
        source = change.source("result", SCOPE, "The coupled model has an invariant image.")
        request = Inquiry("Assess an exploratory claim", "Which alternative survives the new test?",
                          "Model-scoped observation", ("coupled", "independent"), (source,), 2)
        work = change.work("probe", SCOPE, request.payload(), trigger=source)
    return engine, path, work, source


def run(engine, work, investigate, authorize=lambda *_: True):
    return run_once(engine, WORKER, SCOPE, work, authorize=authorize, investigate=investigate)


def test_deferral_learning_and_reopening_survive_fresh_engine(pending):
    engine, path, work, source = pending
    calls = []

    def investigate(payload, snapshots):
        calls.append(payload["question"])
        assert payload["grounds"] == [source.data()]
        assert snapshots[0]["text"] == "The coupled model has an invariant image."
        return RESULT

    stopped = run(engine, work, investigate)
    assert stopped["status"] == "recorded"
    fresh = tirzah.open_json(path, administrator=ADMIN)
    assert fresh.read(WORKER, stopped["work"])["result"] == RESULT
    assert fresh.read(WORKER, work)["status"] == "pending"
    assert run(fresh, work, investigate) == {"status": "conflict"}
    assert calls == ["Which alternative survives the new test?"]


def test_authority_and_current_ground_checked_again_at_publication(pending):
    engine, _, work, source = pending

    def revise_ground(*_):
        with engine.edit(ADMIN, engine.revision(ADMIN, SCOPE)) as change:
            change.source(source.key, SCOPE, "A revised ground", prior=source)
        return RESULT

    assert run(engine, work, revise_ground) == {"status": "conflict"}
    assert engine.read(WORKER, engine.latest(WORKER, SCOPE, "work", work.key))["result"] is None


def test_interruption_requires_explicit_release_and_consumes_capacity(pending):
    engine, path, work, _ = pending

    def interrupt(*_):
        raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        run(engine, work, interrupt)
    fresh = tirzah.open_json(path, administrator=ADMIN)
    claim = fresh.latest(WORKER, SCOPE, "work", work.key)
    assert fresh.read(WORKER, claim)["status"] == "claimed"
    assert run(fresh, claim, interrupt) == {"status": "conflict"}
    recovered = release_interrupted(fresh, WORKER, SCOPE, claim, reason="Explicitly resume after interruption")
    released = recovered["work"]
    assert recovered["attempts_consumed"] == 1
    assert release_interrupted(fresh, WORKER, SCOPE, claim, reason="Stale recovery") == {"status": "conflict"}
    with pytest.raises(KeyboardInterrupt):
        run(fresh, released, interrupt)
    final_claim = fresh.latest(WORKER, SCOPE, "work", work.key)
    trigger = tirzah.Ref(*fresh.read(WORKER, final_claim)["trigger"])
    with fresh.edit(ADMIN, fresh.revision(ADMIN, SCOPE)) as change:
        source = fresh.read(ADMIN, trigger)
        change.source(trigger.key, source["scope"], "Corrected after interruption.", prior=trigger)
    recovered = release_interrupted(fresh, WORKER, SCOPE, final_claim, reason="End exhausted inquiry")
    assert recovered["attempts_consumed"] == 2
    assert run(fresh, recovered["work"], interrupt) == {"status": "budget-exhausted"}


def test_mid_attempt_revocation_prevents_publication(pending):
    engine, _, work, _ = pending

    def revoke(*_):
        with engine.edit(ADMIN, engine.revision(ADMIN, SCOPE)) as change:
            change.grant(WORKER, SCOPE, {"read"})
        return RESULT

    assert run(engine, work, revoke) == {"status": "unavailable"}
    current = engine.latest(ADMIN, SCOPE, "work", work.key)
    assert engine.read(ADMIN, current)["result"] is None


def test_provider_missing_and_host_denied_skip_call(pending):
    engine, _, work, _ = pending
    assert run(engine, work, None) == {"status": "provider-unavailable"}
    assert run(engine, work, lambda *_: pytest.fail("unexpected dispatch"), lambda *_: False) == {"status": "unavailable"}
    assert engine.latest(WORKER, SCOPE, "work", work.key) == work


@pytest.mark.parametrize("disposition", ["no-change", "non-progress"])
def test_stop_dispositions_preserve_the_distinction(pending, disposition):
    engine, _, work, _ = pending
    result = {"disposition": disposition, "reason": "The attempt stopped within its purpose.",
              "learning": [], "reopening": []}
    outcome = run(engine, work, lambda *_: result)
    assert engine.read(WORKER, outcome["work"])["result"] == result


def test_unavailable_provider_after_dispatch_leaves_only_a_claim(pending):
    engine, _, work, _ = pending

    def unavailable(*_):
        raise OSError("Provider disappeared")

    outcome = run(engine, work, unavailable)
    assert outcome["status"] == "provider-unavailable"
    record = engine.read(WORKER, outcome["claim"])
    assert record["status"] == "claimed" and record["result"] is None
