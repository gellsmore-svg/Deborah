# Deborah product IOMR: modelling review

Proposed model only. The runtime is unchanged. PR #21 is unmerged. The model is not approved.

## Tooling

SCL `43c0ba19fd7f52d96137dbcb00998533ba10b0fd`, experimental `iomr-evolved` 2.1.0. Issue #22 names `536abdd` or a subsequently reviewed compatible pin. `43c0ba1` is that later merged main. The 2.1.0 metamodel bytes are unchanged from `536abdd`. The service ran from an extract of that pin. The project was created with `bootstrap_project`.

Model id `deborah`, path `knowledge`. Among the `imk.json` files checked (`abigail`, `deborah`, `ellensuly`, `mahalath`, `tirzah-semantic-engine`) the id is unique. This repository's `main` had no `imk.json`.

## Bootstrap

- `imk.json`: `iomr-evolved` 2.1.0, model path `knowledge`, `model_id` `deborah`.
- `knowledge/metamodel.json`: the shipped 2.1.0 metamodel.
- `knowledge/nodes/records.json` and `knowledge/relationships/links.json`: empty arrays. They are still empty after the proposal.
- `meta/open-questions.md`: the register header only. The four questions are in the proposal and compile on commit.

Base model revision `b397f135c232799781797ce206e8c04ad5774a1b5fd9b1876a962515f95223e6`. `validate_model` on this pin is valid.

## Reconciliation with PR #21

PR #21 remains open and unmerged at `5e4b661` on `iomr/consumer-root`. Its scaffold is `iomr-evolved` 2.0.0 at `meta/iomr-model`, with no `model_id`. `proposal-359562774482048f8079d12d` (100 `capture_source`) and `proposal-0aa1b53d706fee33c0dc2cba` (37 `capture_source`) stay on that branch, still proposed. This branch does not copy those captures and does not merge that PR.

## Proposal

| | |
|---|---|
| Proposal | `proposal-08a5bd5df371f920b8b9f34a` |
| State | `proposed`; approval absent |
| Origin | `ai-inferred`; author claim `Grok` |
| Proposal revision | `d6f527fd19846699b5b78b69c28f03426ba0957f2c7364c1da48e3def8ed5b3b` |
| Base model revision | `b397f135c232799781797ce206e8c04ad5774a1b5fd9b1876a962515f95223e6` |
| Validation | `valid`, 0 findings, `candidate_valid` true |
| Changes | 69: 25 records, 39 relationships, 1 source, 4 questions |
| Destructive changes | none |

The one `stated` record is `decision-process-frame-boundary`. Its text is the Process boundary section, which restates the constraints in issue #22: one narrative and formal process, a checkable frame, a stochastic mark that leaves the step stochastic, no invented capability or action authority, cognition left with the consumer, and capability discovery kept separate.

The root intent `intent-bounded-process-realisation` is `inferred`. Its sentence completes the purpose clause in issue #22. It is not a separate confirmation.

Seven requirements are `derived` restatements of that boundary or of the design-basis sections that quote it. The three refinements, three outcomes, three interactions, the author, both systems, and four requirements are `inferred`. Each inferred record carries its own inference.

`commit_change` on an `ai-inferred` proposal rewrites stored basis to `derived`, records `original_basis` `inferred`, and turns `proposed` record status into `planned`. The change list is what this review shows. That rewrite is not a human statement, and this review does not approve or commit.

## Traceability

`get_intent_coverage` with this proposal id. Every leaf is covered. No untraced outcome. No cycle. `product_ready` is false because the chain records are uncommitted and four questions are open. That is the expected state of an unapproved proposal.

| Intent | Coverage | Open questions | Uncommitted chain records | product_ready |
|---|---|---|---|---|
| intent-bounded-process-realisation | descendant | 4 | 21 | false |
| intent-bounded-realisation | direct | 3 | 9 | false |
| intent-checkable-frame | direct | 3 | 8 | false |
| intent-two-views-one-process | direct | 1 | 6 | false |

## Open questions

All four stay open.

- OQ-001 blocks `requirement-process-does-not-own-cognition`. Which committed Abigail intent a process may frame is unanswered. The nine ids in unapproved `proposal-028ef4af4248ea7e0ab80439` are named in the question context. None is a record here, and there is no federation link.
- OQ-002 blocks `requirement-binds-are-stored-not-resolved`. How a declared capability relates to separate discovery, while a `BINDS` token stays unresolved, is unanswered. Keturah has no id here.
- OQ-003 blocks `requirement-stop-defer-and-uncertainty-are-explicit`. Which stopping and deferral forms the fixture must show beyond `AWAIT` is unanswered.
- OQ-004 blocks `requirement-declared-bounds-before-realisation`. `src/deborah/runtime/interpreter.py` treats a missing allow-list as unrestricted (`None = unrestricted; set = stems`). The product does not adopt that behaviour. Whether an explicit list is required stays open. Risk level High.

## Reuse

| Class | What |
|---|---|
| Retain | Narrative and formal readings of one description. `DETERMINISTIC` and `STOCHASTIC` in `src/cairn_core/tags.py`. `BINDS` stored as tokens in `src/cairn_core/metamodel.py` and left unresolved. Optional step names. Frame validation. The `AWAIT` construct. |
| Adapt | The interpreter's missing allow-list. It is evidence for OQ-004, and it is not a product rule. |
| Create | This product IOMR. The synthetic fixture below. A refusal of an undeclared capability that is not an authority to act. |
| Unknown | Which committed Abigail intents a process may frame. How declared capabilities meet separate discovery. Which stop and deferral forms sit beyond `AWAIT`. |
| Retire | Nothing. |

## Fixture

Specified, and not run. A synthetic three-step process, "answer from local notes". Narrative and formal readings show the same three steps. One step is marked stochastic. One constraint says not to invent a source. One step defers when the notes are insufficient. Validation of the unchanged description is repeatable. A requested capability the process does not declare is refused, and the refusal is not an authority to act. Negative controls: treating a valid frame as permission to act, reporting the stochastic step as deterministic, and inventing a tool the process did not name. No organisational data. No call to Abigail or Keturah.

## Contribution intents

No contribution intent id was created. No reciprocal federation link was added.
