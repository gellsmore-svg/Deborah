# Owner direction on 7 December 2026

Owner direction recorded by gellsmore-svg. [Issue comment](https://github.com/gellsmore-svg/Deborah/issues/22#issuecomment-7492832783)

> Owner decisions and active next experiment are committed in gellsmore-svg/Deborah/blob/7ef9cf93e8dff8771a18794a2f41fd64eb7c3037/BUILD-NEXT.md; draft PR #23. Allow-list explanation requested; OQ-004 is not owner-resolved. Execute model amendment and bounded independent fixture now, with tested increments. Future federation is not a local readiness blocker. No formal approval of amended revision yet.

The opening direction in [BUILD-NEXT.md](../../BUILD-NEXT.md) reads

> Owner accepts general next step, asks for explanation of missing allow-list semantics. Do NOT record OQ-004 as resolved or claim owner has accepted a global default change. See issue #22 and review.

## OQ-001

> OQ-001: candidate contribution to Abigail's realisation of cognitive intentions; future integration separate from independent readiness.

## OQ-002

> OQ-002: consumer-selected capability discovery (Keturah is candidate), BINDS symbolic reference stored not necessarily resolved by Deborah. A valid plan and a discovered capability do not grant permission to execute. Consumer/host supplies a verified effective execution boundary.

## OQ-003

> OQ-003: distinguish completion, deferral, refusal, exhausted budget/capacity and unresolved outcomes; evaluate current AWAIT/stop constructs before adding vocabulary.

## OQ-004

> OQ-004 remains open: actual src/deborah/runtime/interpreter.py _allow_list_from_plan: explicit set used if supplied; otherwise derives stems from plan.assumes; absent/empty assumes -> None (unrestricted by that allow-list). StubHandler checks allow when not None; verify enforcement with real/custom handler, not just stub. Proposed first Abigail-style fixture passes explicit effective allowed capability set, including explicit empty, distinct from missing policy. Preserve current default and public compatibility while investigating scoped mode. No blanket default-deny change authorised. Distinguish declarations/availability from granted authority and applicable process restrictions; declared tools alone are not authorisation.

## Interpreter observation

In src/deborah/runtime/interpreter.py, _allow_list_from_plan uses an explicit set when supplied. Otherwise it derives stems from plan.assumes, with absent or empty assumptions yielding None. None leaves the run unrestricted by that list. StubHandler checks a non-None list, while a custom handler in legacy mode receives the list in context and must enforce its own restrictions. Declarations and discovery confer no execution authority.
