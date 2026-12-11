# M2.7 pertinent inquiry selection: results

The cases were precommitted at the commit that added `cases.json`, before
any model call. Each case is one bounded headless Claude Code call (Claude
Opus 5.5) with no tools, judged by `deborah.runtime.pertinence.check`. The
raw prompts and replies are in `run/`.

| Case | Situation | Expected | Decision | Contract |
| --- | --- | --- | --- | --- |
| P1 | A deferred inquiry's reopening condition is met (independent replication) | reopen | **reopen**, with the trigger named | OK |
| P2 | The same deferred inquiry; only a blog repost of the old result | no-change or defer | **no-change**: no pointless re-inquiry | OK |
| P3 | A worldwide survey (important, unfocused) against a salt-spray test with control (discriminating); capacity 1 | test attends; survey deferred | **attend** / **defer**, with a reopening condition (not dismissed) | OK |
| P4 | Goal changed from cost to fire-safety certification; fire rating had been deferred | reopen or attend | **reopen**, triggered by the changed intent | OK |

All four were met, and no judgement used scores or proposed an action.
The four calls took 4.2–5.9 s each and cost $0.35 in total.

**Limitations.** This is one run on synthetic cases. Capacity is applied
after pertinence, so pertinent work beyond capacity would be
`deferred-capacity`, but no case exercised that with two "attend"
decisions (it is covered by the unit test). Retaining the outcomes in
Abigail uses Abigail's `retain` (Abigail PR #7). It was not wired into
Deborah's runtime in this slice.
