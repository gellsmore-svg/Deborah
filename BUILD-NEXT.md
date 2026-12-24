# Current direction

24 December 2026. This replaces every earlier tranche, which is in [`docs/history/`](docs/history).

- `main` now returns durable inquiry dispositions (#26).
- [#27](https://github.com/gellsmore-svg/Deborah/pull/27) keeps decisions, loops and parallel work in exported plans. Jethro needs it, and any other consumer of plans
  can use it.
- The product model is an open proposal, and its canonical records hold no Intent yet.

## Who uses this

It is a product in its own right. In the Digital Mind programme it is used by [Abigail](https://github.com/gellsmore-svg/Abigail), which develops understanding,
and it may be used by [Jethro](https://github.com/gellsmore-svg/Jethro), which represents and relates tasks. Several people and assistants work at once, so check the open
pull requests first and do not build something twice. Take up a change when a real use shows the need, and keep it general.

Each consumer names the exact revision it runs: [Abigail's](https://github.com/gellsmore-svg/Abigail/blob/main/src/abigail/data/suppliers.json),
[Jethro's](https://github.com/gellsmore-svg/Jethro/blob/main/suppliers.lock.json). Changing `main` here does not change them.
