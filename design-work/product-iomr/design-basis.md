# Deborah — bounded process realisation

7 December 2026. This is the design basis for the product IOMR requested in gellsmore-svg/Deborah#22. Deborah is an independently useful process language. Abigail is a possible later consumer of a framed process, not a required participant, and this model does not name an Abigail record or a federation link. Keturah is a separate capability discovery concern and is not a participant.

The candidate was prepared with SCL `43c0ba19fd7f52d96137dbcb00998533ba10b0fd`, experimental `iomr-evolved` 2.1.0. Issue #22 names `536abdd` or a subsequently reviewed compatible pin. `43c0ba1` is that later merged main: the question-register scope fix and the bootstrap operation are included, and the 2.1.0 metamodel bytes are unchanged from `536abdd`. The project was created with `bootstrap_project`. Model id `deborah`, path `knowledge`.

Main was inspected at `90971ac29f8602cea03c0cec980eefabd80eee71`. PR #21 (`iomr/consumer-root` at `5e4b661`) stays unmerged. Its scaffold is `iomr-evolved` 2.0.0 at `meta/iomr-model`, with no `model_id`. `proposal-359562774482048f8079d12d` and `proposal-0aa1b53d706fee33c0dc2cba` are proposed capture requests of 100 and 37 `capture_source` operations. This branch does not copy those captures, does not overwrite those proposals, and does not merge that PR.

No runtime change, model approval, or network exposure is authorised here.

## Owner purpose

Enable independent consumers to represent, inspect, validate and realise bounded human and AI process descriptions and cross-LLM work, with explicit outcomes, capabilities, constraints, stopping or deferral, and uncertainty.

The sentence completes the purpose clause in issue #22 into an intent. It is not a separate confirmation beyond that request.

## Process boundary

Deborah represents and constrains how a process is realised. A readable narrative view and a formal view describe the same process. The frame is deterministic and checkable. Marking a step stochastic does not turn that step into a pure function. Deborah does not invent a capability and does not invent an action authority. Cognitive purpose and pertinence belong to the consumer of the process. Discovering capabilities is separate from this product. A process may frame work without prescribing every cognitive act as a workflow.

## Two views

One process description has a narrative reading and a formal reading. The step order is the same in both. Formal tags add precision. They do not create a second process. Validation of the frame does not grant permission to perform a step.

## Checkable frame

The same description yields the same validation result. A step marked stochastic stays stochastic after validation. Stopping, deferral and residual uncertainty are visible in the description. They are not hidden by a successful check.

## Bounded realisation

A realisation uses only capabilities the process declares, under the bounds the process states. A caller does not gain a capability by asking for it. Uncertainty that the process leaves open stays visible in the result. The process does not decide whether the work was pertinent.

## Cognition stays outside

Abigail's proposed model `proposal-028ef4af4248ea7e0ab80439` contains intent ids `intent-evolving-understanding`, `intent-differentiate-meaning`, `intent-discover-intentionality`, `intent-continuity`, `intent-preserve-dissonance`, `intent-autonomous-understanding`, `intent-scope-authority`, `intent-visible-accessible-understanding` and `intent-reciprocal-understanding`. That proposal is unapproved. None of those ids is a record in this model. A later contribution can name one only after it is committed. Keturah is not given an id here. `BINDS` tokens are stored and are not resolved by Deborah.

## First fixture

A synthetic three-step process, "answer from local notes", with no organisational data and no call to Abigail or Keturah. The narrative and formal readings show the same three steps. One step is marked stochastic. One constraint says not to invent a source. One step defers when the notes are insufficient. Validation of the unchanged description is repeatable. A requested capability that the process does not declare is refused, and the refusal is not an authority to act. Negative controls: treating a valid frame as permission to act, reporting the stochastic step as deterministic, and inventing a tool the process did not name.

## Open questions

These stay open.

- Which of the proposed Abigail intent ids, once committed, may a Deborah process frame?
- How does a declared capability relate to separate capability discovery without Deborah resolving a `BINDS` token?
- Which stopping and deferral forms must the fixture show beyond the existing `AWAIT` construct?
- The interpreter treats a missing allow-list as unrestricted. Does the product require an explicit list before a realisation?
