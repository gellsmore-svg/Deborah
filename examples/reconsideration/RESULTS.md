# Bounded reconsideration plan (M1)

9 December 2026. Deborah's slice of collective milestone M1, from the first
CURRENT NEXT TRANCHE in [BUILD-NEXT.md](../../BUILD-NEXT.md).

This is an optional, explicit plan that a host can choose for one pending
reconsideration of a meaning change. It is not a process every cognition
step must go through, it does not own any scheduling, it adopts nothing,
and it leaves legacy defaults unchanged. OQ-004 remains open.

```sh
DEBORAH_TIRZAH_ROOT=<tirzah@0dddf75> DEBORAH_MAHALATH_ROOT=<mahalath@efdef76> \
DEBORAH_KETURAH_ROOT=<keturah@faeebb8> PYTHONPATH=src \
  python examples/reconsideration/bounded_reconsideration.py
python -m pytest -q examples/reconsideration/check_bounded_reconsideration.py   # skips without the roots
```

## Suppliers (exact pins; any other revision is refused)

| Supplier | Pin | Role |
| --- | --- | --- |
| Tirzah | `0dddf755e022` | Storage, the durable work item and the plan checkpoint |
| Mahalath | `efdef766ca5d` | The meaning, the recorded shift and its reconsideration request; `resolve_occurrence` |
| Keturah | `faeebb848804` | Discovered declarations and handlers (`examples/cognitive_suppliers.py`) |

## The plan

The plan `ReconsiderMeaning` assumes `tirzah.page_latest` and
`mahalath.resolve_occurrence`:

1. Find the pending reconsideration (a CALL step).
2. Resolve the term as it now reads (a CALL step).
3. A gated human DECISION, with the alternatives `accept` (no change for
   dependent reading), `reject` (a review is requested) and `open`.

The host binds the exact declaration revisions and inputs it approved, and
validates them before any dispatch. The bound handler is trusted, not a
sandbox. Decision steps go to Deborah's own `gated_decision_outcome`, which
never invents a verdict.

## What happened

| Control | Outcome |
| --- | --- |
| Missing, empty or wildcard (`tirzah.*`, `mahalath.*`) scope | `refused` with 0 supplier calls |
| Partial scope (`tirzah.page_latest` only) | Step 1 runs, step 2 is refused: `refused` with 1 call |
| Declaration drift (changed description) | Refused when binding |
| Capacity of one step (`max_steps=1`) after claiming the work | `blocked` after 1 call. The checkpoint is stored in Tirzah as a source revision in the scope |
| Resumed from the durable checkpoint, no verdict yet | Step 1 is reused, not called again. Step 2 is called. Terminal `open` with "awaiting gated human decision". The work is released back to `pending` |
| What the resumed run found | "verified" is `ambiguous` between the old and the shifted meaning. The uncertainty is kept, not forced |
| Verdict `accept` injected later | Terminal `complete` with 0 supplier calls. Published `{"outcome": "no-change", "adopted": false}` through `complete(expect_current=(trigger,))` |
| The same verdict published again | Refused, with the store revision unchanged |
| No verdict injected | Nothing is published (the check raises "No recorded verdict") |
| Principal without grants | `blocked`, because the supplier's own boundary refuses the read |
| Meanings after the plan | Both senses are unchanged; the plan adopted nothing |

## Limits

- The verdict here is injected by the test as an independent reviewer
  would supply it. No human review took place.
- Plan checkpoints are stored as ordinary Tirzah source revisions in the
  work's scope. A dedicated checkpoint record would be a Tirzah question.
- Steps are reused after resumption because the trusted handler checks for
  checkpointed artifacts. The Deborah runtime itself re-dispatches unless
  a handler does this.
- The partial-scope case shows that a plan can run part-way before being
  refused. Scope is checked step by step, not for the whole plan up front.

## IOMR amendment through SCL

`update_proposal` through SCL main `a84347d`, which contains the reviewed
`13f11014`. Only the proposal file changed, so the managed paths are still
byte-exact.

| Item | Value |
| --- | --- |
| Base model revision | `b397f135c232799781797ce206e8c04ad5774a1b5fd9b1876a962515f95223e6` (unchanged) |
| Proposal | `proposal-08a5bd5df371f920b8b9f34a` |
| Revision | `46556929b508…` → `dbbca84003a60572d3366e5c282d3c559645004991a0390c116a8fe02ee9742f` |
| Preview | Valid with 0 findings, nothing destructive, 74 changes. Candidate `1467eb8d5e719b8681eff27e59eff37bf8ddf3b5b195e3c119d656faf0cbe6c4`; digest `2b3938e27979992f2653be23be9f5bc2eb78808a6eebaf046efdcd9f02def2a5` |
| State | `proposed`, `approval_verified: false`. Nothing was approved. |

The amendment made three kinds of change:

- **Two sources:** the M1 tranche at `8be61c9`, and this file at `944c4f3`.
- **Evidence on five existing requirements**, recorded as observed
  evidence, not as fulfilment:
  - stopping, deferral and uncertainty are explicit;
  - uncertainty remains visible;
  - no invented capability;
  - the process does not own cognition;
  - declared bounds come before realisation.
- **One new stated requirement:** publication only from a recorded
  verdict.

OQ-004 gains the evidence about scope enforcement and stays open.
