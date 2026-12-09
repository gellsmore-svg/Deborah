"""Opt-in checks for the M1 bounded reconsideration plan (needs pinned supplier roots)."""

import os
import sys
from pathlib import Path

import pytest

if not all(os.environ.get(v) for v in ("DEBORAH_TIRZAH_ROOT", "DEBORAH_MAHALATH_ROOT", "DEBORAH_KETURAH_ROOT")):
    pytest.skip("set DEBORAH_TIRZAH_ROOT, DEBORAH_MAHALATH_ROOT and DEBORAH_KETURAH_ROOT", allow_module_level=True)
sys.path.insert(0, str(Path(__file__).resolve().parent))

import bounded_reconsideration as example  # noqa: E402

example.setup_paths()


@pytest.fixture(scope="module")
def report(tmp_path_factory):
    return example.exercise(tmp_path_factory.mktemp("reconsideration"))


def test_scope_and_drift_controls_refuse_before_dispatch(report):
    scopes = report["scope_controls"]
    for label in ("missing", "empty", "wildcard"):
        assert scopes[label] == {"terminal": "refused", "calls": []}
    # A partial scope runs only what it allows, then refuses the rest.
    assert scopes["partial"] == {"terminal": "refused", "calls": ["tirzah.page_latest"]}
    assert scopes["static-partial"] == {"terminal": "refused", "calls": []}
    assert report["drift"] == "refused at binding"


def test_interruption_resumption_and_preserved_uncertainty(report):
    assert report["interrupted"]["terminal"] == "blocked"
    assert report["interrupted"]["calls"] == ["tirzah.page_latest"]
    resumed = report["resumed"]
    assert resumed["calls"] == ["mahalath.resolve_occurrence"]  # the checkpointed step is not repeated
    assert resumed["terminal"] == "open" and resumed["unresolved"]
    assert resumed["current_reading"]["state"] == "ambiguous"
    assert resumed["work"] == "pending"


def test_verdict_is_injected_published_once_and_adopts_nothing(report):
    decided = report["decided"]
    assert decided["terminal"] == "complete" and decided["calls"] == []
    assert decided["verdict"]["selected"] == "accept"
    assert decided["published"]["outcome"] == "no-change" and decided["published"]["adopted"] is False
    assert report["duplicate_publication"] == "refused"
    assert report["meanings_unchanged"] == ["the checksum matched", "a successful clean-machine restore"]


def test_supplier_boundary_still_blocks_an_ungranted_principal(report):
    assert report["denied_principal"]["terminal"] == "blocked"


def test_no_verdict_means_no_publication(tmp_path, monkeypatch):
    original = example.run_plan

    def without_verdict(handler, **kwargs):
        kwargs["decisions"] = None
        return original(handler, **kwargs)

    monkeypatch.setattr(example, "run_plan", without_verdict)
    with pytest.raises(RuntimeError, match="No recorded verdict"):
        example.exercise(tmp_path)
