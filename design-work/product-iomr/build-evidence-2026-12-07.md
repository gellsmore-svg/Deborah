# Deborah independent build evidence

## Model revision for review

- SCL `89a44c2cde2594f5a8036c372a5b6222c925fea1` with `iomr-evolved` 2.1.0.
- Proposal `proposal-08a5bd5df371f920b8b9f34a`.
- Canonical base `b397f135c232799781797ce206e8c04ad5774a1b5fd9b1876a962515f95223e6`.
- Previous proposal revision `d6f527fd19846699b5b78b69c28f03426ba0957f2c7364c1da48e3def8ed5b3b`.
- Amended proposal revision `46556929b50840fcd4f245dc5ebe998f336c085c733b3596fd8c47e0a8957de8`.
- SCL `validate_proposal` returned `valid` with zero findings. `validate_model` returned `valid` for the canonical base.

OQ-001 is open. OQ-002 is resolved. OQ-003 is resolved. OQ-004 is open. The local open-question blocker is `OQ-004` for `requirement-declared-bounds-before-realisation`. The collective integration question names the proposed contribution without tying local readiness to future federation. SCL traces all four intent rows in the candidate. The candidate still awaits approval and integration, so the coverage report shows all four rows as pending.

- `intent-bounded-process-realisation` via its three refinements
- `intent-bounded-realisation` → `outcome-bounded-run`
- `intent-checkable-frame` → `outcome-repeatable-frame-check`
- `intent-two-views-one-process` → `outcome-inspectable-process`

The owner's statements are anchored in [the owner direction](owner-direction-2026-12-07.md). The proposal records directly supported requirements with submitted basis `stated`. Experimental implementation choices below are engineering conclusions. In an SCL preview of this `ai-inferred` proposal, provenance retains the submitted `claimed_basis` and normalises `original_basis` to `inferred`, effective basis to `derived`, and proposed record status to `planned`. The proposal remains pending. Canonical records still contain zero model records.

## Observations

The same Cairn document supplies the ordered narrative and formal PLAN views. The formal view retains the symbolic `BINDS` reference and one stochastic step. Repeatable validation dispatches nothing. A local custom handler supplies note evidence, draws a candidate reading with a seeded sampler, and defers at `AWAIT` when no supporting note is available. The fixture observes completion, an open deferral with a reason, refusal, and a blocked run with an explicit step-bound event. Existing constructs carried these distinctions.

In legacy mode `_allow_list_from_plan` uses an explicit set, including an empty one, or derives stems from `plan.assumes`. Missing or empty assumptions yield `None`, which imposes no restriction through that list. The interpreter passes the list in context. `StubHandler` enforces its own checks when the list is present. Other legacy handlers remain responsible for enforcement.

In the opt-in `enforce_capability_scope` mode the interpreter checks requested stems against both the plan's assumptions and the explicit host list before invoking the handler. The fixture observes zero handler calls for an undeclared request, a denied request, a misleading tool hint, an empty allow-list and a missing explicit list. A missing list refuses the scoped run before steps begin. An empty list allows capability-free steps and refuses capability dispatch. This check covers the capabilities identified by the PLAN and trusts the handler to carry out the declared step. The host still verifies authority and supplies the effective set. This experiment used no external tools or products.

OQ-004 remains an owner decision about the wider default. The new check is opt-in and applies at the interpreter's dispatch seam.

## Verification

- Baseline `PYTHONPATH=src .venv/bin/python -m pytest -q` returned 215 passed.
- Focused `PYTHONPATH=src .venv/bin/python -m pytest -q tests/test_bounded_notes.py` returned 8 passed.
- Final `PYTHONPATH=src .venv/bin/python -m pytest -q` returned 223 passed.
