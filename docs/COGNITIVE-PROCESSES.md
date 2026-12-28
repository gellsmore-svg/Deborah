# Cognitive processes that outlast a session

Thinking something through often takes longer than one session, and may be done by one model today and by another tomorrow.
`deborah.runtime.cognition` keeps such work in one piece. It calls no model and stores nothing. The consumer keeps the
records.

## A process

A process is an ordinary PLAN. The fields it already has say what is needed:

| Field | What it says here |
| --- | --- |
| `INTENT` | what the process is for |
| `ASSUMES` | what has to be there first |
| `REEVALUATE_WHEN` | what gives rise to it. Required |
| `OUTCOMES` | when it may stop. Required |
| the steps | what is to be done, with `PURPOSE` and `OUTPUT` |

`process(text)` reads one. `concerns(definition, happened)` compares a happening with the words under `REEVALUATE_WHEN`, and
does not guess at others.

## An undertaking

`begin` applies a process to one matter. `advance` gives back the record after some work, and leaves the earlier one as it
was. All of its changes hold, or none.

```python
work = begin(weigh, "Whether the bell rang", because="Two reports disagree.", by="model-a", at=now)
work = advance(work, weigh, {
    "done": [{"step": "1", "found": "It was taken as settled in May.", "refs": ["..."]}],
    "branches": [{"id": "wind", "what": "Whether wind can ring it", "from": "1"}],
    "rest": {"because": "The session is ending.", "until": ["next session"]}}, by="model-a", at=now)
outlook(work, weigh)   # everything another model needs in order to go on
```

- It cannot be finished while a step or a branch is open. What does not apply is set aside with a reason, and what is put
  off says when to reopen it.
- Resting says what should wake it. `wakes` compares that with what happened.
- A finding that repeats an earlier one is kept, and does not count as progress. After two sessions that found nothing new,
  `outlook` says that it is getting nowhere. Only wording is compared, so a model that repeats itself in other words is not
  caught.
- A process can be revised while it is being applied. `adapt` keeps what was found, opens new and reworded steps, and keeps
  a dropped step as history.

An undertaking says what was done and found. It does not say that a finding is true, and being finished is not agreement.
